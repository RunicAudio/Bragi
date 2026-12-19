# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Capture audio, manage input devices, and send sound to Bragi's pitch and chord analysis."""

import os
import time
import logging
import queue
import asyncio
import threading
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

# sounddevice selects its ASIO-capable PortAudio DLL at import time.
# Enable that backend on Windows while leaving other platforms unchanged.
# setdefault preserves an explicit user override (for example, "0").
if sys.platform == "win32":
    os.environ.setdefault("SD_ENABLE_ASIO", "1")

import sounddevice as sd

from core.app_state import AppState, LivePitch
from dsp.chromagram import ChromagramAnalyzer
from dsp.pitch_tracker import PitchTracker
from storage.db_manager import DatabaseManager
from domain.pitch_tolerance import TRAINER_PITCH_TOLERANCE_CENTS


logger = logging.getLogger('bragi.audio')


class AudioEngine:
    """Central DSP manager driving microphone streaming, device selection, and dual DSP analysis."""

    _instance: Optional["AudioEngine"] = None

    def __init__(self, sample_rate: int = 44100, block_size: int = 2048) -> None:
        self.sample_rate = sample_rate
        self.block_size = block_size

        self.app_state = AppState.get_instance()
        self.pitch_tracker = PitchTracker(sample_rate=sample_rate)
        self.chroma_analyzer = ChromagramAnalyzer(sample_rate=sample_rate)

        # Rolling 4096-sample buffer ensuring analysis always receives full windows
        self._pcm_buffer = np.zeros(4096, dtype=np.float32)

        self.stream: Optional[sd.InputStream] = None

        # Persistent audio input preferences.
        self.db = DatabaseManager.get_instance()
        self.asio_input_channels: List[int] = []

        # Runtime device index and persistent device identity.
        self.device_id: Optional[int] = None
        self.device_key: Optional[str] = None

        self._initialize_input_device()
        self._load_asio_input_channels()

        self.is_running = False

        # Background DSP worker infrastructure
        self._audio_queue = queue.Queue(maxsize=4)
        self._dsp_thread: Optional[threading.Thread] = None
        self._dsp_stop_event = threading.Event()
        self._analysis_lock = threading.Lock()

        self._ui_page = None
        self._ui_page_lock = threading.Lock()

        self._arpeggio_history: List[Tuple[int, float]] = []
        self._last_ui_notify_time = 0.0
        self._active_strum_pcs: Set[int] = set()
        self._last_error_log_times: Dict[str, float] = {}

    @classmethod
    def get_instance(cls) -> "AudioEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _get_system_default_input_id(self) -> Optional[int]:
        """Return the operating system's current default input device ID."""
        try:
            default_device_id = sd.default.device[0]
            if default_device_id is None:
                return None

            default_device_id = int(default_device_id)
            return default_device_id if default_device_id >= 0 else None
        except (IndexError, TypeError, ValueError, AttributeError):
            return None

    def _preferred_input_host_api(self) -> str:
        """Return the native host API preferred for the current platform."""
        if sys.platform == "win32":
            return "windows wasapi"
        if sys.platform == "darwin":
            return "core audio"
        if sys.platform.startswith("linux"):
            return "alsa"
        return ""

    def get_input_devices(
        self,
        show_all: bool = False,
        include_technical: bool = False,
    ) -> List[Dict[str, Any]]:
        """Return a curated set of distinct inputs, not every PortAudio alias.

        Standard mode shows up to six useful devices. Advanced mode adds
        ASIO and other supported APIs while still suppressing low-level
        DirectSound/WDM-KS aliases. include_technical is reserved for
        diagnostics and exposes every PortAudio endpoint.
        """
        import re

        input_devices = []

        try:
            devices = sd.query_devices()
            host_apis = sd.query_hostapis()
            system_default_id = self._get_system_default_input_id()
            preferred_api = self._preferred_input_host_api()
            saved_key = self.db.get_setting("audio_input_device")

            for device_id, device in enumerate(devices):
                channels = int(device.get("max_input_channels", 0))
                if channels <= 0:
                    continue

                host_api_index = device.get("hostapi")
                if (
                    host_api_index is not None
                    and 0 <= int(host_api_index) < len(host_apis)
                ):
                    host_api_name = host_apis[int(host_api_index)].get(
                        "name", "Unknown host API"
                    )
                else:
                    host_api_name = "Unknown host API"

                name = str(device.get("name", "Unknown input")).strip()
                is_default = device_id == system_default_id
                logger.debug(
                    "Detected input endpoint %s: %s (%s channels, %s)%s",
                    device_id,
                    name,
                    channels,
                    host_api_name,
                    " [SYSTEM DEFAULT]" if is_default else "",
                )

                if not include_technical:
                    api = host_api_name.casefold()
                    if api in {"windows directsound", "windows wdm-ks"}:
                        continue
                    if not show_all and api == "asio":
                        continue
                    # Standard mode keeps the operating system's default input when available.
                    # Otherwise, it uses the preferred audio API for this platform.
                    if (
                        not show_all
                        and not is_default
                        and preferred_api
                        and api != preferred_api
                        and f"{host_api_name}|{name}|{channels}ch" != saved_key
                    ):
                        continue

                # Remove driver labels so one physical input is not shown multiple times.
                identity_name = re.split(r"\s+\(", name, maxsplit=1)[0]
                identity_name = " ".join(identity_name.casefold().split())
                if not identity_name:
                    identity_name = name.casefold()

                device_key = f"{host_api_name}|{name}|{channels}ch"
                input_devices.append({
                    "id": device_id,
                    "key": device_key,
                    "name": name,
                    "channels": channels,
                    "default_samplerate": device.get(
                        "default_samplerate", 44100
                    ),
                    "host_api": host_api_name,
                    "is_default": is_default,
                    "_identity": identity_name,
                })

            # Try the saved input first, then the operating system default,
            # and finally the preferred audio API for this platform.
            selected_by_name = {}

            def backend_priority(candidate):
                if candidate["key"] == saved_key:
                    return 0
                if candidate["is_default"]:
                    return 1
                if (
                    preferred_api
                    and candidate["host_api"].casefold() == preferred_api
                ):
                    return 2
                if candidate["host_api"].casefold() == "asio":
                    return 3
                return 4

            if not include_technical:
                for device in input_devices:
                    identity = device["_identity"]
                    existing = selected_by_name.get(identity)
                    if (
                        existing is None
                        or backend_priority(device) < backend_priority(existing)
                    ):
                        selected_by_name[identity] = device

            if include_technical:
                # Diagnostic mode intentionally preserves every raw endpoint.
                pass
            else:
                input_devices = list(selected_by_name.values())

            if not include_technical and not show_all:
                # Show physical interfaces and microphones before virtual audio devices.
                def display_priority(device):
                    name = device["name"].casefold()
                    score = 0 if device["is_default"] else 10
                    if any(token in name for token in (
                        "headrush", "focusrite", "scarlett", "usb audio",
                        "microphone", "headset", "input",
                    )):
                        score -= 4
                    if any(token in name for token in (
                        "voicemeeter", "virtual", "reaper", "rearoute",
                    )):
                        score += 8
                    if (
                        preferred_api
                        and device["host_api"].casefold() == preferred_api
                    ):
                        score -= 1
                    return (
                        score,
                        device["name"].casefold(),
                        device["id"],
                    )

                input_devices.sort(key=display_priority)
                input_devices = input_devices[:6]
            else:
                input_devices.sort(
                    key=lambda device: (
                        not device["is_default"],
                        device["name"].casefold(),
                        device["host_api"].casefold(),
                        device["id"],
                    )
                )

            for device in input_devices:
                device.pop("_identity", None)

            mode = (
                "technical endpoints" if include_technical
                else "advanced devices" if show_all
                else "curated devices"
            )
            logger.debug("Returning %s input device(s) in %s mode.", len(input_devices), mode)

        except Exception as error:
            logger.error(
                "Failed to query audio devices: %s",
                error,
                exc_info=logger.isEnabledFor(logging.DEBUG),
            )

        return input_devices

    def _initialize_input_device(self) -> None:
        """Restore the saved input device or use the host API default."""

        devices = self.get_input_devices(show_all=True)

        if not devices:
            self.device_id = None
            self.device_key = None
            logger.warning("No input devices are currently available.")
            return

        saved_key = self.db.get_setting("audio_input_device")

        selected_device = None

        if saved_key:
            selected_device = next(
                (
                    device for device in devices
                    if device["key"] == saved_key
                ),
                None,
            )

            if selected_device:
                logger.debug("Restored saved input: %s", selected_device["name"])
            else:
                logger.warning("Saved input is unavailable. Using the system default.")

        if selected_device is None:
            selected_device = next(
                (
                    device for device in devices
                    if device["is_default"]
                ),
                None,
            )

        if selected_device is None:
            # If there is no operating system default, use the preferred device order.
            # The advanced list may put virtual devices first alphabetically.
            curated_devices = self.get_input_devices()
            selected_device = (
                curated_devices[0] if curated_devices else devices[0]
            )

        self.device_id = selected_device["id"]
        self.device_key = selected_device["key"]

        logger.info("Audio input selected: %s (%s).", selected_device["name"], selected_device["host_api"])

    def _log_throttled_error(
        self,
        key: str,
        message: str,
        error: Exception,
        interval: float = 5.0,
    ) -> None:
        """Limit repeated audio-thread errors to one message per interval."""
        now = time.monotonic()
        last_logged = self._last_error_log_times.get(key, 0.0)
        if now - last_logged < interval:
            return

        self._last_error_log_times[key] = now
        logger.error(
            "%s: %s",
            message,
            error,
            exc_info=logger.isEnabledFor(logging.DEBUG),
        )
    def set_ui_page(self, page) -> None:
        """Register or detach the Flet page safely across threads."""
        with self._ui_page_lock:
            self._ui_page = page

    def _dispatch_live_pitch(self, live_pitch: LivePitch) -> None:
        """Queue a UI update without creating a coroutine on the DSP thread.

        Flet's Page.run_task creates the coroutine before submitting it to the
        event loop. If that loop has closed, submission can fail and leave the
        coroutine unawaited. Queue a plain callback instead; the coroutine is
        created only after that callback is running on the event loop.
        """

        with self._ui_page_lock:
            page = self._ui_page

            if page is None:
                return

            try:
                loop = page.session.connection.loop
                loop.call_soon_threadsafe(
                    self._schedule_live_pitch,
                    page,
                    live_pitch,
                )
            except (AttributeError, RuntimeError):
                # The page may already be closing. No coroutine has been created,
                # so there is nothing left to clean up.
                if self._ui_page is page:
                    self._ui_page = None

    def _schedule_live_pitch(
        self,
        page,
        live_pitch: LivePitch,
    ) -> None:
        """Publish the pitch update on the page's own event loop."""

        with self._ui_page_lock:
            if self._ui_page is not page:
                return

        # This callback runs on Flet's event loop. Schedule the async update here
        # instead of creating its coroutine on the audio processing thread.
        coroutine = self._publish_live_pitch(live_pitch)
        try:
            asyncio.create_task(coroutine)
        except RuntimeError:
            coroutine.close()
            with self._ui_page_lock:
                if self._ui_page is page:
                    self._ui_page = None

    def set_device(self, device_key: str) -> None:
        """Switch inputs only when the requested stream starts successfully."""

        devices = self.get_input_devices(show_all=True)
        selected_device = next(
            (device for device in devices if device["key"] == device_key),
            None,
        )

        if selected_device is None:
            logger.warning("Requested input device is unavailable: %s", device_key)
            return

        if self.device_key == device_key and self.is_running:
            return

        previous_id = self.device_id
        previous_key = self.device_key
        previous_asio_channels = list(self.asio_input_channels)
        was_running = self.is_running

        self.stop()
        self.device_id = selected_device["id"]
        self.device_key = selected_device["key"]
        self._load_asio_input_channels()

        logger.info("Switching audio input to %s (%s).", selected_device["name"], selected_device["host_api"])

        if was_running:
            self.start()

            if not self.is_running:
                logger.warning("Selected input failed. Restoring the previous working input.")
                self.device_id = previous_id
                self.device_key = previous_key
                self.asio_input_channels = previous_asio_channels
                if previous_id is not None:
                    self.start()
                return

        self.db.set_setting("audio_input_device", self.device_key)

    def _asio_channels_setting_key(self) -> Optional[str]:
        """Return the per-device preference key for ASIO channel routing."""
        if not self.device_key:
            return None
        return f"asio_input_channels:{self.device_key}"

    def _query_selected_device_info(self) -> Tuple[Dict[str, Any], str]:
        """Return selected input metadata and its PortAudio host API name."""
        if self.device_id is not None:
            info = sd.query_devices(self.device_id, "input")
        else:
            info = sd.query_devices(kind="input")

        host_api_index = int(info.get("hostapi", -1))
        host_apis = sd.query_hostapis()
        host_api_name = (
            str(host_apis[host_api_index].get("name", ""))
            if 0 <= host_api_index < len(host_apis)
            else ""
        )
        return info, host_api_name

    @staticmethod
    def _default_asio_channels(max_channels: int, device_name: str = "") -> List[int]:
        """Choose a useful default without assuming a particular ASIO interface."""
        if "headrush core" in device_name.casefold() and max_channels >= 4:
            # Preserve the established HeadRush processed stereo default.
            return [2, 3]
        return [0, 1] if max_channels >= 2 else [0]

    def _load_asio_input_channels(self) -> None:
        """Load per-device ASIO routing, migrating the previous HeadRush preference."""
        self.asio_input_channels = []
        if self.device_id is None:
            return

        try:
            info, host_api_name = self._query_selected_device_info()
            if host_api_name.casefold() != "asio":
                return

            max_channels = int(info.get("max_input_channels", 0))
            if max_channels < 1:
                return

            setting_key = self._asio_channels_setting_key()
            saved_value = (
                self.db.get_setting(setting_key)
                if setting_key else None
            )
            if saved_value:
                try:
                    selectors = [int(value) for value in str(saved_value).split(",")]
                    if (
                        len(selectors) in (1, 2)
                        and len(set(selectors)) == len(selectors)
                        and all(0 <= value < max_channels for value in selectors)
                    ):
                        self.asio_input_channels = selectors
                        return
                except (TypeError, ValueError):
                    logger.warning("Ignoring invalid saved ASIO channel routing.")

            device_name = str(info.get("name", ""))
            legacy_mode = self.db.get_setting("headrush_asio_input_mode")
            legacy_selectors = {
                "processed_stereo": [2, 3],
                "processed_left": [2],
                "processed_right": [3],
                "dry_guitar": [4],
            }
            if "headrush core" in device_name.casefold() and legacy_mode in legacy_selectors:
                candidate = legacy_selectors[legacy_mode]
                if all(channel < max_channels for channel in candidate):
                    self.asio_input_channels = candidate
                    return

            self.asio_input_channels = self._default_asio_channels(
                max_channels, device_name
            )
        except Exception as error:
            logger.warning("Could not load ASIO channel routing: %s", error)

    def get_asio_input_channel_options(self) -> List[Tuple[str, str]]:
        """Return all supported mono inputs and stereo channel pairs for the selected ASIO device."""
        if self.device_id is None:
            return []

        try:
            info, host_api_name = self._query_selected_device_info()
            if host_api_name.casefold() != "asio":
                return []
            max_channels = int(info.get("max_input_channels", 0))
        except Exception as error:
            logger.warning("Could not inspect ASIO input channels: %s", error)
            return []

        options = [
            (str(channel), f"Mono — Input {channel + 1}")
            for channel in range(max_channels)
        ]
        options.extend(
            (
                f"{left},{right}",
                f"Stereo — Inputs {left + 1} + {right + 1}",
            )
            for left in range(max_channels)
            for right in range(left + 1, max_channels)
        )
        return options

    def set_asio_input_channels(self, selectors: List[int]) -> bool:
        """Set one mono channel or two independently selected ASIO channels."""
        if self.device_id is None:
            raise ValueError("No audio input device is selected.")

        info, host_api_name = self._query_selected_device_info()
        if host_api_name.casefold() != "asio":
            raise ValueError("The selected audio device does not use ASIO.")

        max_channels = int(info.get("max_input_channels", 0))
        selected = [int(channel) for channel in selectors]
        if (
            len(selected) not in (1, 2)
            or len(set(selected)) != len(selected)
            or any(channel < 0 or channel >= max_channels for channel in selected)
        ):
            raise ValueError(
                f"Select one or two distinct ASIO inputs between 1 and {max_channels}."
            )

        if selected == self.asio_input_channels:
            return True

        previous = list(self.asio_input_channels)
        was_running = self.is_running
        self.stop()
        self.asio_input_channels = selected

        if was_running:
            self.start()
            if not self.is_running:
                logger.warning(
                    "ASIO input routing %s failed. Restoring %s.",
                    selected,
                    previous,
                )
                self.asio_input_channels = previous
                self.start()
                return False

        setting_key = self._asio_channels_setting_key()
        if setting_key:
            self.db.set_setting(
                setting_key,
                ",".join(str(channel) for channel in selected),
            )
        logger.info("ASIO input channels set to %s.", [channel + 1 for channel in selected])
        return True

    def start(self) -> None:
        if self.is_running:
            return

        # Do not start a replacement worker if the previous worker is still running.
        if self._dsp_thread is not None:
            if self._dsp_thread.is_alive():
                self._dsp_thread.join(timeout=3.0)

            if self._dsp_thread.is_alive():
                logger.error("Previous DSP worker is still active; refusing to start a second worker.")
                return

            self._dsp_thread = None

        # Inspect the selected device and determine its native audio backend.
        asio_channel_selectors = None
        try:
            dev_info, host_api_name = self._query_selected_device_info()
            native_sr = int(dev_info.get("default_samplerate", 44100))
            max_channels = max(1, int(dev_info.get("max_input_channels", 1)))

            if host_api_name.casefold() == "asio":
                if not self.asio_input_channels:
                    self.asio_input_channels = self._default_asio_channels(
                        max_channels, str(dev_info.get("name", ""))
                    )
                asio_channel_selectors = list(self.asio_input_channels)
                if (
                    len(asio_channel_selectors) not in (1, 2)
                    or len(set(asio_channel_selectors)) != len(asio_channel_selectors)
                    or any(
                        channel < 0 or channel >= max_channels
                        for channel in asio_channel_selectors
                    )
                ):
                    raise ValueError(
                        f"Invalid ASIO channel selection {asio_channel_selectors} "
                        f"for a device with {max_channels} input channel(s)."
                    )
                logger.debug(
                    "ASIO input routing uses channel(s) %s.",
                    [channel + 1 for channel in asio_channel_selectors],
                )

        except Exception as error:
            logger.error(
                "Could not query the selected audio device: %s",
                error,
                exc_info=logger.isEnabledFor(logging.DEBUG),
            )
            native_sr = self.sample_rate
            max_channels = 1

        # Try the device's preferred sample rate before using a common fallback rate.
        sample_rates = [
            native_sr,
            48000 if native_sr != 48000 else 44100,
        ]

        # ASIO requires explicit physical channel selectors. Other backends
        # retain the existing channel-count fallback behavior.
        if asio_channel_selectors is not None:
            try:
                channel_configs = [(
                    len(asio_channel_selectors),
                    sd.AsioSettings(channel_selectors=asio_channel_selectors),
                )]
            except Exception as error:
                logger.error(
                    "Could not configure ASIO input channels %s: %s",
                    asio_channel_selectors,
                    error,
                    exc_info=logger.isEnabledFor(logging.DEBUG),
                )
                return
        else:
            channel_configs = [
                (channels, None)
                for channels in range(1, max_channels + 1)
            ]

        # Prepare the background audio processing thread.
        self._dsp_stop_event.clear()

        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break

        self._pcm_buffer = np.zeros(4096, dtype=np.float32)
        self._last_ui_notify_time = 0.0

        # Clear pitch and chord history when the input changes so the new stream
        # does not use audio captured from the previous device.
        self.clear_arpeggio_buffer()

        self._dsp_thread = threading.Thread(
            target=self._process_audio_queue,
            name="Bragi-DSP",
            daemon=True,
        )
        self._dsp_thread.start()

        self.is_running = True

        for sample_rate in sample_rates:
            for channels, extra_settings in channel_configs:
                self.stream = None

                try:
                    self.sample_rate = sample_rate
                    self.pitch_tracker.set_sample_rate(sample_rate)
                    self.chroma_analyzer.sample_rate = sample_rate

                    stream_kwargs = {
                        "device": self.device_id,
                        "samplerate": sample_rate,
                        "blocksize": self.block_size,
                        "channels": channels,
                        "callback": self._audio_callback,
                    }
                    if extra_settings is not None:
                        stream_kwargs["extra_settings"] = extra_settings

                    self.stream = sd.InputStream(**stream_kwargs)

                    self.stream.start()

                    logger.info("Audio stream started: %s Hz, %s channel(s).", sample_rate, channels)
                    return

                except Exception as e:
                    logger.debug("Audio stream attempt failed at %s Hz with %s channel(s): %s", sample_rate, channels, e)

                    if self.stream is not None:
                        try:
                            self.stream.close()
                        except Exception:
                            pass

                        self.stream = None

        logger.error("All audio stream start attempts failed.")
        self.stop()


    def stop(self) -> None:
        self.is_running = False

        # Try to stop and close the stream separately so one failure does not skip the other.
        stream = self.stream
        self.stream = None

        if stream is not None:
            try:
                stream.stop()
            except Exception as e:
                logger.warning("Audio stream stop warning: %s", e)

            try:
                stream.close()
            except Exception as e:
                logger.warning("Audio stream close warning: %s", e)

        # Give the audio processing thread time to finish its queued work.
        self._dsp_stop_event.set()

        if self._dsp_thread is not None:
            if self._dsp_thread is not threading.current_thread():
                self._dsp_thread.join(timeout=3.0)

            if not self._dsp_thread.is_alive():
                self._dsp_thread = None

    @staticmethod
    def _convert_to_mono(indata: np.ndarray) -> np.ndarray:
        """Convert captured audio to mono for pitch and chroma analysis.

        Stereo channels are averaged to preserve a centered mono signal. If
        the channels are strongly phase-canceling, use the stronger channel
        instead so the downmix does not erase the instrument fundamental.
        """
        # PortAudio provides audio as frames with one column per channel.
        # Select the channels before converting the data so input errors
        # are handled by the callback's existing error handler.
        if isinstance(indata, np.ndarray) and indata.ndim == 1:
            return indata.astype(np.float32, copy=True)

        samples = np.asarray(indata[:, :], dtype=np.float32)

        if samples.ndim != 2 or samples.shape[1] == 0:
            raise ValueError("Audio input must contain one or more channels.")

        if samples.shape[1] == 1:
            return samples[:, 0].copy()

        mono = np.mean(samples, axis=1, dtype=np.float32)
        channel_rms = np.sqrt(np.mean(samples * samples, axis=0))
        strongest_channel = int(np.argmax(channel_rms))
        strongest_rms = float(channel_rms[strongest_channel])
        mono_rms = float(np.sqrt(np.mean(mono * mono)))

        # If the stereo channels cancel each other, use the stronger channel.
        # Otherwise, combine both channels into one signal.
        if strongest_rms > 1e-8 and mono_rms < strongest_rms * 0.25:
            return samples[:, strongest_channel].copy()

        return mono.astype(np.float32, copy=False)

    def _audio_callback(self, indata: np.ndarray, _frames: int, _time_info, _status) -> None:
        """Capture audio, downmix it to mono, and enqueue it for DSP."""
        if not self.is_running:
            return

        try:
            audio_samples = self._convert_to_mono(indata)

            try:
                self._audio_queue.put_nowait(audio_samples)
            except queue.Full:
                # Drop the oldest audio block when the queue is full so recent audio is processed.
                try:
                    self._audio_queue.get_nowait()
                except queue.Empty:
                    pass

                try:
                    self._audio_queue.put_nowait(audio_samples)
                except queue.Full:
                    pass

        except Exception as error:
            self._log_throttled_error(
                "audio_callback",
                "Audio callback error",
                error,
            )

    def _process_audio_queue(self) -> None:
        """Process queued audio independently of the PortAudio callback."""

        while not self._dsp_stop_event.is_set() or not self._audio_queue.empty():
            try:
                audio_samples = self._audio_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                n_samples = len(audio_samples)

                # Keep the rolling buffer filled with the most recent audio samples.
                if n_samples >= 4096:
                    self._pcm_buffer = audio_samples[-4096:].astype(np.float32)
                elif n_samples > 0:
                    self._pcm_buffer = np.roll(self._pcm_buffer, -n_samples)
                    self._pcm_buffer[-n_samples:] = audio_samples

                now = time.time()

                # Track the main note being played.
                live_pitch = self.pitch_tracker.process_frame(self._pcm_buffer)

                # Update shared chord detection data safely.
                with self._analysis_lock:
                    active_strum_pcs, chrome_vec = self.chroma_analyzer.process_frame(
                        self._pcm_buffer
                    )

                    self._active_strum_pcs = active_strum_pcs

                    if (
                        not live_pitch.is_silent
                        and abs(live_pitch.cents_deviation) <= TRAINER_PITCH_TOLERANCE_CENTS
                    ):
                        pc = live_pitch.pitch_class
                        if pc >= 0:
                            self._arpeggio_history.append((pc, now))

                    self._arpeggio_history = [
                        (pc, timestamp)
                        for pc, timestamp in self._arpeggio_history
                        if now - timestamp <= 2.5
                    ]

                # Limit UI pitch updates to about 20 times per second.
                if now - self._last_ui_notify_time >= 0.05:
                    self._last_ui_notify_time = now

                    if not self._dsp_stop_event.is_set():
                        self._dispatch_live_pitch(live_pitch)

            except Exception as error:
                self._log_throttled_error(
                    "dsp_worker",
                    "DSP worker error",
                    error,
                )


    async def _publish_live_pitch(self, live_pitch: LivePitch) -> None:
        """Publish pitch changes through Flet's event loop."""
        self.app_state.update_live_pitch(live_pitch)

    def get_active_strum_pcs(self) -> Set[int]:
        with self._analysis_lock:
            return set(self._active_strum_pcs)


    def get_accumulated_arpeggio_pcs(self) -> Set[int]:
        now = time.time()
        with self._analysis_lock:
            return {
                pc for pc, timestamp in self._arpeggio_history
                if now - timestamp <= 2.5
            }


    def clear_arpeggio_buffer(self) -> None:
        with self._analysis_lock:
            self._arpeggio_history.clear()
            self.chroma_analyzer.clear()
            self._active_strum_pcs.clear()
