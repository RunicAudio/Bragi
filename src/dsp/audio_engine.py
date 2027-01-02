# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Capture audio, manage input devices, and send sound to Bragi's pitch and chord analysis."""

import asyncio
import logging
import os
import queue
import sys
import threading
import time
from typing import Any, Callable, Optional, Protocol

import numpy as np

# sounddevice selects its ASIO-capable PortAudio DLL at import time.
# Enable that backend on Windows while leaving other platforms unchanged.
# setdefault preserves an explicit user override (for example, "0").
if sys.platform == "win32":
    os.environ.setdefault("SD_ENABLE_ASIO", "1")

import sounddevice as sd

from domain.pitch_data import LivePitch
from domain.pitch_tolerance import TRAINER_PITCH_TOLERANCE_CENTS
from domain.vocal_analysis_data import VocalPitchAnalysis
from dsp.adapters import DSPAdapterFactory, DefaultDSPAdapterFactory
from dsp.audio.audio_config import AudioInputConfig
from dsp.audio.backend_capabilities import build_input_stream_configuration
from dsp.audio.channel_router import route_input_channels

logger = logging.getLogger("bragi.audio")


class AudioSettingsPort(Protocol):
    """Settings capability consumed by the audio engine."""

    def get_setting(self, key: str, default: str | None = None) -> str | None: ...

    def set_setting(self, key: str, value: str) -> None: ...


class _InMemoryAudioSettings:
    """Fallback settings store for isolated engine use and tests."""

    def __init__(self) -> None:
        self._values: dict[str, str] = {}

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        return self._values.get(key, default)

    def set_setting(self, key: str, value: str) -> None:
        self._values[key] = value


class AudioEngine:
    """Central DSP manager driving microphone streaming, device selection, and dual DSP analysis."""

    _instance: Optional["AudioEngine"] = None
    SYSTEM_DEFAULT_DEVICE_KEY = "__system_default__"

    def __init__(
        self,
        sample_rate: int = 48000,
        block_size: int = 2048,
        settings_port: AudioSettingsPort | None = None,
        live_pitch_publisher: Callable[[LivePitch], None] | None = None,
        adapter_factory: DSPAdapterFactory | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.block_size = block_size

        self._live_pitch_publisher = live_pitch_publisher or (lambda _pitch: None)
        self.adapter_factory = adapter_factory or DefaultDSPAdapterFactory()
        self.pitch_tracker = self.adapter_factory.create_pitch_detector(sample_rate)
        self.chroma_analyzer = self.adapter_factory.create_pitch_class_analyzer(
            sample_rate
        )
        self.vocal_analyzer = self.adapter_factory.create_vocal_analyzer(sample_rate)
        self._vocal_listener: Callable[[VocalPitchAnalysis], None] | None = None
        self._vocal_listener_lock = threading.Lock()
        self._vocal_analyzer_lock = threading.Lock()
        self._vocal_warmup_samples_remaining = 0

        # Rolling 4096-sample buffer ensuring analysis always receives full windows
        self._pcm_buffer = np.zeros(4096, dtype=np.float32)

        self.stream: sd.InputStream | None = None
        self._asio_stereo_input = False
        self._callback_channel_indices: tuple[int, ...] = (0,)
        self._input_route_strategy = "software-channel-extraction"

        # Persistent, backend-independent audio input preferences.
        self.settings = settings_port or _InMemoryAudioSettings()
        self.input_channels: list[int] = []

        # Runtime device index and persistent device identity.
        self.device_id: int | None = None
        self.device_key: str | None = None

        self._initialize_input_device()
        self._load_input_channels()

        self.is_running = False

        # Background DSP worker infrastructure
        self._audio_queue = queue.Queue(maxsize=4)
        self._dsp_thread: threading.Thread | None = None
        self._dsp_stop_event = threading.Event()
        self._analysis_lock = threading.Lock()

        self._ui_page = None
        self._ui_page_lock = threading.Lock()

        self._arpeggio_history: list[tuple[int, float]] = []
        self._last_ui_notify_time = 0.0
        self._active_strum_pcs: set[int] = set()
        self._last_error_log_times: dict[str, float] = {}

    @classmethod
    def get_instance(
        cls,
        settings_port: AudioSettingsPort | None = None,
        live_pitch_publisher: Callable[[LivePitch], None] | None = None,
        adapter_factory: DSPAdapterFactory | None = None,
    ) -> "AudioEngine":
        if cls._instance is None:
            cls._instance = cls(
                settings_port=settings_port,
                live_pitch_publisher=live_pitch_publisher,
                adapter_factory=adapter_factory,
            )
        elif (
            settings_port is not None
            or live_pitch_publisher is not None
            or adapter_factory is not None
        ):
            raise RuntimeError(
                "AudioEngine has already been created; dependencies cannot be replaced."
            )
        return cls._instance

    def _get_system_default_input_id(self) -> int | None:
        """Return the operating system's current default input device ID."""
        try:
            default_device_id = sd.default.device[0]
            if default_device_id is None:
                return None

            default_device_id = int(default_device_id)
            return default_device_id if default_device_id >= 0 else None
        except (IndexError, TypeError, ValueError, AttributeError):
            return None

    def get_system_default_input_route(self) -> dict[str, Any] | None:
        """Return the dynamic operating-system default input route when available."""
        if self._get_system_default_input_id() is None:
            return None
        return {
            "id": None,
            "key": self.SYSTEM_DEFAULT_DEVICE_KEY,
            "name": "System Default",
            "channels": 0,
            "default_samplerate": self.sample_rate,
            "host_api": "System Default",
            "is_default": True,
            "is_system_default": True,
        }

    def get_input_devices(
        self,
        show_all: bool = False,
        include_technical: bool = False,
    ) -> list[dict[str, Any]]:
        """Return selectable input endpoints reported by PortAudio.

        Keep the same physical device selectable through different host APIs
        (for example, WASAPI and ASIO on Windows). Duplicate labels are only
        collapsed within the same host API. The operating-system default is
        always retained and displayed first. The saved route follows it, then
        ASIO is prioritized without hiding or replacing other devices.

        Normal mode collapses duplicate labels within each host API.
        show_all exposes those otherwise-collapsed endpoints in the advanced
        device list. include_technical preserves every raw endpoint for diagnostics.
        """
        import re

        input_devices = []

        try:
            devices = sd.query_devices()
            host_apis = sd.query_hostapis()
            system_default_id = self._get_system_default_input_id()
            saved_key = self.settings.get_setting("audio_input_device")

            for device_id, device in enumerate(devices):
                channels = int(device.get("max_input_channels", 0))
                if channels <= 0:
                    continue

                host_api_index = device.get("hostapi")
                if host_api_index is not None and 0 <= int(host_api_index) < len(
                    host_apis
                ):
                    host_api_name = host_apis[int(host_api_index)].get(
                        "name", "Unknown host API"
                    )
                else:
                    host_api_name = "Unknown host API"

                name = str(device.get("name", "Unknown input")).strip()
                is_default = device_id == system_default_id
                device_key = f"{host_api_name}|{name}|{channels}ch"
                logger.debug(
                    "Detected input endpoint %s: %s (%s channels, %s)%s",
                    device_id,
                    name,
                    channels,
                    host_api_name,
                    " [SYSTEM DEFAULT]" if is_default else "",
                )

                # Remove driver labels so one physical input is not shown multiple times.
                identity_name = re.split(r"\s+\(", name, maxsplit=1)[0]
                identity_name = " ".join(identity_name.casefold().split())
                if not identity_name:
                    identity_name = name.casefold()

                input_devices.append(
                    {
                        "id": device_id,
                        "key": device_key,
                        "name": name,
                        "channels": channels,
                        "default_samplerate": device.get("default_samplerate", 48000),
                        "host_api": host_api_name,
                        "is_default": is_default,
                        "_identity": identity_name,
                    }
                )

            # Collapse duplicate labels only within the same host API.
            # The same interface exposed through WASAPI and ASIO must remain
            # independently selectable because the backends can behave differently.
            selected_by_backend = {}

            if not include_technical and not show_all:
                for device in input_devices:
                    identity = (
                        device["host_api"].casefold(),
                        device["_identity"],
                    )
                    existing = selected_by_backend.get(identity)
                    candidate_priority = (
                        not device["is_default"],
                        device["key"] != saved_key,
                        device["id"],
                    )
                    if existing is None:
                        selected_by_backend[identity] = device
                    else:
                        existing_priority = (
                            not existing["is_default"],
                            existing["key"] != saved_key,
                            existing["id"],
                        )
                        if candidate_priority < existing_priority:
                            selected_by_backend[identity] = device

                input_devices = list(selected_by_backend.values())

            # Never let backend preference displace the OS default. ASIO is
            # simply listed next, followed by every other available endpoint.
            input_devices.sort(
                key=lambda device: (
                    not device["is_default"],
                    device["key"] != saved_key,
                    device["host_api"].casefold() != "asio",
                    device["name"].casefold(),
                    device["host_api"].casefold(),
                    device["id"],
                )
            )

            for device in input_devices:
                device.pop("_identity", None)

            mode = (
                "technical endpoints"
                if include_technical
                else "advanced devices"
                if show_all
                else "curated devices"
            )
            logger.debug(
                "Returning %s input device(s) in %s mode.", len(input_devices), mode
            )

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

        saved_key = self.settings.get_setting("audio_input_device")

        selected_device = None

        if saved_key == self.SYSTEM_DEFAULT_DEVICE_KEY:
            selected_device = self.get_system_default_input_route()
        elif saved_key:
            selected_device = next(
                (device for device in devices if device["key"] == saved_key),
                None,
            )

            if selected_device:
                logger.debug("Restored saved input: %s", selected_device["name"])
            else:
                logger.warning("Saved input is unavailable. Using the system default.")

        if selected_device is None:
            # Use PortAudio's default-device selector instead of pinning the
            # current endpoint index. A stream opened with device=None follows
            # the OS default whenever Bragi opens or restarts the stream.
            selected_device = self.get_system_default_input_route()

        if selected_device is None:
            selected_device = next(
                (device for device in devices if device["is_default"]),
                None,
            )

        if selected_device is None:
            # Without an OS default, choose a non-ASIO endpoint first.
            # ASIO remains available as an explicit user choice or final fallback.
            curated_devices = self.get_input_devices()
            # Prefer a non-ASIO input when the OS has no default. ASIO is
            # highlighted in the chooser, but must not silently take over
            # another available backend during automatic initialization.
            selected_device = next(
                (
                    device
                    for device in curated_devices
                    if device["host_api"].casefold() != "asio"
                ),
                curated_devices[0] if curated_devices else devices[0],
            )

        self.device_id = selected_device["id"]
        self.device_key = selected_device["key"]

        logger.info(
            "Audio input selected: %s (%s).",
            selected_device["name"],
            selected_device["host_api"],
        )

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

    def set_vocal_analysis_listener(
        self,
        listener: Callable[[VocalPitchAnalysis], None] | None,
    ) -> None:
        """Enable or disable vocal analysis delivery on the DSP worker.

        The listener runs on the background DSP thread and must not update Flet
        controls directly. It should hand results to the UI event loop if needed.
        Passing None disables vocal analysis without affecting guitar tracking.
        """
        if listener is not None and not callable(listener):
            raise TypeError("listener must be callable or None.")

        with self._vocal_listener_lock:
            self._vocal_listener = listener
            if listener is None:
                self._vocal_warmup_samples_remaining = 0
            else:
                # Include queued blocks, one potentially in-flight block, and a
                # complete fresh analysis window before accepting vocal results.
                with self._audio_queue.mutex:
                    queued_samples = sum(
                        len(samples) for samples in self._audio_queue.queue
                    )
                self._vocal_warmup_samples_remaining = (
                    queued_samples + 4096 + max(4096, self.block_size)
                )
        with self._vocal_analyzer_lock:
            self.vocal_analyzer.reset()

    def _consume_vocal_warmup_samples(
        self,
        listener: Callable[[VocalPitchAnalysis], None],
        sample_count: int,
    ) -> bool:
        """Return true only after this listener has a fresh full PCM window."""
        with self._vocal_listener_lock:
            if listener is not self._vocal_listener:
                return False
            if self._vocal_warmup_samples_remaining > 0:
                self._vocal_warmup_samples_remaining = max(
                    0,
                    self._vocal_warmup_samples_remaining - sample_count,
                )
            return self._vocal_warmup_samples_remaining == 0

    def _get_vocal_analysis_listener(
        self,
    ) -> Callable[[VocalPitchAnalysis], None] | None:
        """Return the current vocal listener safely across threads."""
        with self._vocal_listener_lock:
            return self._vocal_listener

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

        if device_key == self.SYSTEM_DEFAULT_DEVICE_KEY:
            selected_device = self.get_system_default_input_route()
        else:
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
        previous_input_channels = list(self.input_channels)
        was_running = self.is_running
        vocal_listener = self._get_vocal_analysis_listener()

        # Do not let queued samples from the old input enter an active vocal
        # attempt while the stream is being replaced.
        if vocal_listener is not None:
            self.set_vocal_analysis_listener(None)

        self.stop()
        self.device_id = selected_device["id"]
        self.device_key = selected_device["key"]
        self._load_input_channels()

        logger.info(
            "Switching audio input to %s (%s).",
            selected_device["name"],
            selected_device["host_api"],
        )

        if was_running:
            self.start()

            if not self.is_running:
                logger.warning(
                    "Selected input failed. Restoring the previous working input."
                )
                self.device_id = previous_id
                self.device_key = previous_key
                self.input_channels = previous_input_channels
                if previous_id is not None or previous_key is not None:
                    self.start()
                if vocal_listener is not None:
                    self.set_vocal_analysis_listener(vocal_listener)
                return

        if vocal_listener is not None:
            self.set_vocal_analysis_listener(vocal_listener)
        self.settings.set_setting("audio_input_device", self.device_key)

    @property
    def asio_input_channels(self) -> list[int]:
        """Compatibility alias for older UI and tests; routing is now generic."""
        return self.input_channels

    @asio_input_channels.setter
    def asio_input_channels(self, channels: list[int]) -> None:
        self.input_channels = list(channels)

    def _input_channels_setting_key(self) -> str | None:
        if not self.device_key:
            return None
        return f"audio_input_channels:{self.device_key}"

    def _asio_channels_setting_key(self) -> str | None:
        """Return the legacy ASIO preference key for migration compatibility."""
        if not self.device_key:
            return None
        return f"asio_input_channels:{self.device_key}"

    def _query_selected_device_info(self) -> tuple[dict[str, Any], str]:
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

    def get_selected_device_details(self) -> dict[str, Any]:
        """Return technical details for the currently selected input route."""
        info, host_api_name = self._query_selected_device_info()
        return {
            "name": str(info.get("name", "Unknown input")),
            "host_api": host_api_name or "Unknown host API",
            "device_id": self.device_id,
            "channels": int(info.get("max_input_channels", 0)),
            "sample_rate": int(info.get("default_samplerate", self.sample_rate)),
            "selected_channels": [channel + 1 for channel in self.input_channels],
            "route_strategy": self._input_route_strategy,
            "route": (
                "System Default (resolved when the stream opens)"
                if self.device_key == self.SYSTEM_DEFAULT_DEVICE_KEY
                else "Direct device endpoint"
            ),
        }

    @staticmethod
    def _default_input_channels(max_channels: int, host_api_name: str) -> list[int]:
        """Preserve the former ASIO stereo default; use mono elsewhere."""
        if max_channels < 1:
            return []
        if host_api_name.casefold() == "asio" and max_channels >= 2:
            return [0, 1]
        return [0]

    def _load_input_channels(self) -> None:
        """Load generic per-device routing, migrating existing ASIO preferences."""
        self.input_channels = []
        try:
            info, host_api_name = self._query_selected_device_info()
            max_channels = int(info.get("max_input_channels", 0))
            if max_channels < 1:
                return
            setting_key = self._input_channels_setting_key()
            saved_value = (
                self.settings.get_setting(setting_key) if setting_key else None
            )
            if not saved_value and host_api_name.casefold() == "asio":
                legacy_key = self._asio_channels_setting_key()
                saved_value = (
                    self.settings.get_setting(legacy_key) if legacy_key else None
                )

            config = AudioInputConfig.parse(saved_value)
            if config is not None:
                try:
                    config.validate_for_device(max_channels)
                    self.input_channels = list(config.channels)
                    return
                except ValueError:
                    logger.warning(
                        "Ignoring saved audio input routing outside device range."
                    )
            self.input_channels = self._default_input_channels(
                max_channels, host_api_name
            )
        except Exception as error:
            logger.warning("Could not load input channel routing: %s", error)

    def _load_asio_input_channels(self) -> None:
        """Backward-compatible alias; all input devices now use generic routing."""
        self._load_input_channels()

    def get_input_channel_options(self) -> list[tuple[str, str]]:
        """Return mono and stereo routing options for the selected input device."""
        try:
            info, _host_api_name = self._query_selected_device_info()
            max_channels = int(info.get("max_input_channels", 0))
        except Exception as error:
            logger.warning("Could not inspect input channels: %s", error)
            return []
        options = [
            (str(channel), f"Mono — Input {channel + 1}")
            for channel in range(max_channels)
        ]
        options.extend(
            (f"{left},{right}", f"Stereo — Inputs {left + 1} + {right + 1}")
            for left in range(max_channels)
            for right in range(left + 1, max_channels)
        )
        return options

    def get_asio_input_channel_options(self) -> list[tuple[str, str]]:
        """Backward-compatible alias for the former ASIO-only selector."""
        try:
            _info, host_api_name = self._query_selected_device_info()
        except Exception:
            return []
        if host_api_name.casefold() != "asio":
            return []
        return self.get_input_channel_options()

    def set_input_channels(self, selectors: list[int]) -> bool:
        """Set one mono input or two independently selected physical inputs."""
        if self.device_id is None and self.device_key != self.SYSTEM_DEFAULT_DEVICE_KEY:
            raise ValueError("No audio input device is selected.")
        info, host_api_name = self._query_selected_device_info()
        config = AudioInputConfig.from_channels(selectors)
        config.validate_for_device(int(info.get("max_input_channels", 0)))
        selected = list(config.channels)
        if selected == self.input_channels:
            return True

        previous = list(self.input_channels)
        was_running = self.is_running
        self.stop()
        self.input_channels = selected
        if was_running:
            self.start()
            if not self.is_running:
                logger.warning(
                    "Input channel routing %s failed. Restoring %s.",
                    selected,
                    previous,
                )
                self.input_channels = previous
                self.start()
                return False

        setting_key = self._input_channels_setting_key()
        if setting_key:
            serialized = config.serialize()
            self.settings.set_setting(setting_key, serialized)
            if host_api_name.casefold() == "asio":
                legacy_key = self._asio_channels_setting_key()
                if legacy_key:
                    self.settings.set_setting(legacy_key, serialized)
        logger.info(
            "Audio input channels set to %s.", [channel + 1 for channel in selected]
        )
        return True

    def set_asio_input_channels(self, selectors: list[int]) -> bool:
        """Backward-compatible ASIO setter; generic routing is used internally."""
        _info, host_api_name = self._query_selected_device_info()
        if host_api_name.casefold() != "asio":
            raise ValueError("The selected audio device does not use ASIO.")
        return self.set_input_channels(selectors)

    def start(self) -> None:
        if self.is_running:
            return

        self._asio_stereo_input = False

        # Do not start a replacement worker if the previous worker is still running.
        if self._dsp_thread is not None:
            if self._dsp_thread.is_alive():
                self._dsp_thread.join(timeout=3.0)

            if self._dsp_thread.is_alive():
                logger.error(
                    "Previous DSP worker is still active; refusing to start a second worker."
                )
                return

            self._dsp_thread = None

        # Resolve the selected physical channels through the active host API.
        try:
            dev_info, host_api_name = self._query_selected_device_info()
            native_sr = int(dev_info.get("default_samplerate", 48000))
            max_channels = int(dev_info.get("max_input_channels", 0))
            if not self.input_channels:
                self.input_channels = self._default_input_channels(
                    max_channels, host_api_name
                )
            input_config = AudioInputConfig.from_channels(self.input_channels)
            input_config.validate_for_device(max_channels)
            (
                stream_channels,
                extra_settings,
                callback_indices,
                route_strategy,
            ) = build_input_stream_configuration(
                sd,
                host_api_name,
                input_config.channels,
            )
            channel_configs = [
                (stream_channels, extra_settings, callback_indices, route_strategy)
            ]
            if route_strategy == "software-channel-extraction":
                channel_configs.extend(
                    (
                        capture_width,
                        extra_settings,
                        callback_indices,
                        route_strategy,
                    )
                    for capture_width in range(stream_channels + 1, max_channels + 1)
                )
            logger.debug(
                "Audio route: %s; physical input(s) %s; capture width %s.",
                route_strategy,
                [channel + 1 for channel in input_config.channels],
                stream_channels,
            )
        except Exception as error:
            logger.error(
                "Could not configure the selected audio input route: %s",
                error,
                exc_info=logger.isEnabledFor(logging.DEBUG),
            )
            self.stop()
            return

        # Prefer 48 kHz; fall back to the device's reported native sample rate.
        sample_rates = [48000] if native_sr == 48000 else [48000, native_sr]

        # Prepare the background audio processing thread.
        self._dsp_stop_event.clear()

        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break

        self._pcm_buffer = np.zeros(4096, dtype=np.float32)
        self._last_ui_notify_time = 0.0

        # A listener can remain attached across a device restart. Require a fresh
        # PCM window after every stream start so old-device or queued samples
        # cannot be delivered as the beginning of a new vocal attempt.
        with self._vocal_listener_lock:
            self._vocal_warmup_samples_remaining = (
                4096 + max(4096, self.block_size)
                if self._vocal_listener is not None
                else 0
            )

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
            for (
                channels,
                extra_settings,
                callback_indices,
                route_strategy,
            ) in channel_configs:
                self.stream = None

                try:
                    self._asio_stereo_input = len(self.input_channels) == 2
                    self._callback_channel_indices = callback_indices
                    self._input_route_strategy = route_strategy
                    self.sample_rate = sample_rate
                    self.pitch_tracker.set_sample_rate(sample_rate)
                    self.chroma_analyzer.sample_rate = sample_rate
                    with self._vocal_analyzer_lock:
                        self.vocal_analyzer.sample_rate = sample_rate
                        self.vocal_analyzer.reset()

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

                    logger.info(
                        "Audio stream started: %s Hz, %s channel(s).",
                        sample_rate,
                        channels,
                    )
                    return

                except Exception as e:
                    logger.debug(
                        "Audio stream attempt failed at %s Hz with %s channel(s): %s",
                        sample_rate,
                        channels,
                        e,
                    )

                    self._asio_stereo_input = False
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
        self._asio_stereo_input = False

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

    def _audio_callback(
        self, indata: np.ndarray, _frames: int, _time_info, _status
    ) -> None:
        """Capture audio, downmix it to mono, and enqueue it for DSP."""
        if not self.is_running:
            return

        try:
            audio_samples = route_input_channels(indata, self._callback_channel_indices)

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

                # Vocal analysis is opt-in and shares this worker's PCM window.
                # It never runs in the PortAudio callback or alters guitar DSP.
                vocal_listener = self._get_vocal_analysis_listener()
                if vocal_listener is not None and self._consume_vocal_warmup_samples(
                    vocal_listener, n_samples
                ):
                    try:
                        with self._vocal_analyzer_lock:
                            vocal_result = self.vocal_analyzer.analyze_frame(
                                self._pcm_buffer,
                                timestamp=time.monotonic(),
                            )
                        if self._get_vocal_analysis_listener() is vocal_listener:
                            vocal_listener(vocal_result)
                    except Exception as error:
                        self._log_throttled_error(
                            "vocal_analysis",
                            "Vocal analysis processing error",
                            error,
                        )

                # Update shared chord detection data safely.
                with self._analysis_lock:
                    active_strum_pcs, chrome_vec = self.chroma_analyzer.process_frame(
                        self._pcm_buffer
                    )

                    self._active_strum_pcs = active_strum_pcs

                    if (
                        not live_pitch.is_silent
                        and abs(live_pitch.cents_deviation)
                        <= TRAINER_PITCH_TOLERANCE_CENTS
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
        self._live_pitch_publisher(live_pitch)

    def get_active_strum_pcs(self) -> set[int]:
        with self._analysis_lock:
            return set(self._active_strum_pcs)

    def get_accumulated_arpeggio_pcs(self) -> set[int]:
        now = time.time()
        with self._analysis_lock:
            return {
                pc for pc, timestamp in self._arpeggio_history if now - timestamp <= 2.5
            }

    def clear_arpeggio_buffer(self) -> None:
        with self._analysis_lock:
            self._arpeggio_history.clear()
            self.chroma_analyzer.clear()
            self._active_strum_pcs.clear()
