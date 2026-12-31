# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
from unittest.mock import MagicMock

import numpy as np
import pytest

from domain.pitch_data import LivePitch
from dsp.audio_engine import AudioEngine


class FakeAppState:
    def __init__(self):
        self.updated_pitch = None

    def update_live_pitch(self, pitch):
        self.updated_pitch = pitch


@pytest.fixture
def audio_engine(monkeypatch):
    fake_state = FakeAppState()

    class FakeDatabase:
        def __init__(self):
            self.settings = {}

        def get_setting(self, key, default=None):
            return self.settings.get(key, default)

        def set_setting(self, key, value):
            self.settings[key] = value

    fake_db = FakeDatabase()

    devices = [
        {
            "name": "Output Device",
            "max_input_channels": 0,
            "default_samplerate": 44100,
            "hostapi": 1,
        },
        {
            "name": "Microphone Array",
            "max_input_channels": 2,
            "default_samplerate": 44100,
            "hostapi": 1,
        },
        {
            "name": "Multichannel Audio Interface",
            "max_input_channels": 6,
            "default_samplerate": 48000,
            "hostapi": 1,
        },
        {
            "name": "Alternate API Input",
            "max_input_channels": 2,
            "default_samplerate": 48000,
            "hostapi": 0,
        },
    ]

    host_apis = [
        {
            "name": "MME",
            "default_input_device": -1,
        },
        {
            "name": "Windows WASAPI",
            "default_input_device": 2,
        },
    ]

    def query_devices(device=None, kind=None):
        if kind == "input":
            return devices[1]
        if device is None:
            return devices
        return devices[device]

    monkeypatch.setattr(
        "dsp.audio_engine.sd.query_devices",
        query_devices,
    )

    monkeypatch.setattr(
        "dsp.audio_engine.sd.query_hostapis",
        lambda *args, **kwargs: host_apis,
    )

    monkeypatch.setattr(
        "dsp.audio_engine.sd.default.device",
        [1, -1],
    )

    engine = AudioEngine(
        settings_port=fake_db,
        live_pitch_publisher=fake_state.update_live_pitch,
    )

    yield engine

    engine.stop()


class TestAudioEngineInitialization:
    def test_initializes_with_default_sample_rate(self, audio_engine):
        assert audio_engine.sample_rate == 48000

    def test_initializes_with_default_block_size(self, audio_engine):
        assert audio_engine.block_size == 2048

    def test_initializes_with_dynamic_system_default_route(self, audio_engine):
        assert audio_engine.device_id is None
        assert audio_engine.device_key == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY

    def test_initializes_stopped(self, audio_engine):
        assert audio_engine.is_running is False

    def test_initializes_4096_sample_buffer(self, audio_engine):
        assert len(audio_engine._pcm_buffer) == 4096

    def test_initializes_empty_audio_queue(self, audio_engine):
        assert audio_engine._audio_queue.empty()

    def test_initializes_dsp_components_at_matching_sample_rate(self, audio_engine):
        assert audio_engine.pitch_tracker.sample_rate == 48000
        assert audio_engine.chroma_analyzer.sample_rate == 48000

    def test_does_not_auto_select_asio_when_no_system_default_exists(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "ASIO Interface",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "System Audio Input",
                "hostapi": 1,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "ASIO"}, {"name": "Windows WASAPI"}],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.default.device",
            [-1, -1],
        )

        engine = AudioEngine()
        try:
            assert engine.device_id == 1
            assert engine.device_key.startswith("Windows WASAPI|")
        finally:
            engine.stop()


class TestAudioDeviceDiscovery:
    def test_discovers_all_input_devices_across_host_apis(self, audio_engine):
        devices = audio_engine.get_input_devices()

        assert len(devices) == 3
        assert {device["host_api"] for device in devices} == {
            "MME",
            "Windows WASAPI",
        }
        assert all(device["channels"] > 0 for device in devices)
        assert devices[0]["is_default"] is True

        advanced = audio_engine.get_input_devices(show_all=True)
        assert {(device["name"], device["host_api"]) for device in advanced} == {
            ("Microphone Array", "Windows WASAPI"),
            ("Multichannel Audio Interface", "Windows WASAPI"),
            ("Alternate API Input", "MME"),
        }

    def test_keeps_same_interface_selectable_through_wasapi_and_asio(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "Shared Interface",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Shared Interface",
                "hostapi": 1,
                "max_input_channels": 4,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "Windows WASAPI"}, {"name": "ASIO"}],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: 0,
        )

        visible = audio_engine.get_input_devices()

        assert [(device["name"], device["host_api"]) for device in visible] == [
            ("Shared Interface", "Windows WASAPI"),
            ("Shared Interface", "ASIO"),
        ]
        assert visible[0]["is_default"] is True

    def test_asio_is_prioritized_but_never_replaces_system_default(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "System Default Microphone",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "ASIO Interface",
                "hostapi": 1,
                "max_input_channels": 4,
                "default_samplerate": 48000,
            },
            {
                "name": "Other Input",
                "hostapi": 2,
                "max_input_channels": 2,
                "default_samplerate": 44100,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
                {"name": "MME"},
            ],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: 0,
        )

        visible = audio_engine.get_input_devices()

        assert [device["host_api"] for device in visible] == [
            "Windows WASAPI",
            "ASIO",
            "MME",
        ]
        assert visible[0]["is_default"] is True

    def test_prioritizes_saved_route_after_system_default_and_before_asio(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "System Default",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "ASIO Interface",
                "hostapi": 1,
                "max_input_channels": 4,
                "default_samplerate": 48000,
            },
            {
                "name": "Saved Interface",
                "hostapi": 2,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Other Input",
                "hostapi": 3,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "ASIO"},
                {"name": "Windows WASAPI"},
                {"name": "DirectSound"},
            ],
        )
        monkeypatch.setattr(audio_engine, "_get_system_default_input_id", lambda: 0)
        audio_engine.settings.set_setting(
            "audio_input_device", "Windows WASAPI|Saved Interface|2ch"
        )

        visible = audio_engine.get_input_devices()

        assert [device["name"] for device in visible] == [
            "System Default",
            "Saved Interface",
            "ASIO Interface",
            "Other Input",
        ]

    def test_deduplicates_labels_only_within_the_same_host_api(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "Interface Input (Driver A)",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Interface Input (Driver B)",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Interface Input",
                "hostapi": 1,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "Windows WASAPI"}, {"name": "ASIO"}],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: None,
        )

        visible = audio_engine.get_input_devices()
        advanced = audio_engine.get_input_devices(show_all=True)

        assert len(visible) == 2
        assert len(advanced) == 3
        assert {device["host_api"] for device in visible} == {
            "Windows WASAPI",
            "ASIO",
        }

    @pytest.mark.parametrize(
        "host_api_name",
        [
            "Windows DirectSound",
            "Windows WDM-KS",
            "ALSA",
            "JACK",
            "PulseAudio",
            "Core Audio",
        ],
    )
    def test_keeps_system_default_from_any_host_api(
        self, audio_engine, monkeypatch, host_api_name
    ):
        devices = [
            {
                "name": "Default Input",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Other Input",
                "hostapi": 1,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": host_api_name},
                {"name": "Other Host API"},
            ],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: 0,
        )

        visible = audio_engine.get_input_devices()

        assert len(visible) == 2
        assert visible[0]["id"] == 0
        assert visible[0]["host_api"] == host_api_name
        assert visible[0]["is_default"] is True

    def test_system_default_wins_when_same_host_api_labels_are_deduplicated(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "Shared Input (Saved Alias)",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "Shared Input (System Default Alias)",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "Core Audio"}],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: 1,
        )
        audio_engine.settings.set_setting(
            "audio_input_device",
            "Core Audio|Shared Input (Saved Alias)|2ch",
        )

        visible = audio_engine.get_input_devices()

        assert len(visible) == 1
        assert visible[0]["id"] == 1
        assert visible[0]["is_default"] is True

    def test_does_not_limit_standard_input_list_to_six_devices(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": f"Input {index}",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            }
            for index in range(9)
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "Core Audio"}],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: 0,
        )

        visible = audio_engine.get_input_devices()

        assert len(visible) == 9
        assert visible[0]["is_default"] is True

    def test_diagnostic_mode_preserves_raw_duplicate_endpoints(
        self, audio_engine, monkeypatch
    ):
        devices = [
            {
                "name": "Main Microphone",
                "hostapi": 0,
                "max_input_channels": 2,
                "default_samplerate": 44100,
            },
            {
                "name": "Main Microphone",
                "hostapi": 1,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
            {
                "name": "WDM Microphone",
                "hostapi": 2,
                "max_input_channels": 2,
                "default_samplerate": 48000,
            },
        ]
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: devices if not args else devices[args[0]],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "Windows WDM-KS"},
            ],
        )
        monkeypatch.setattr(
            audio_engine,
            "_get_system_default_input_id",
            lambda: None,
        )

        normal = audio_engine.get_input_devices()
        diagnostic = audio_engine.get_input_devices(include_technical=True)

        assert len(normal) == 3
        assert len(diagnostic) == 3

    def test_failed_device_switch_restores_previous_input(
        self, audio_engine, monkeypatch
    ):
        devices = audio_engine.get_input_devices(show_all=True)
        previous = next(device for device in devices if device["id"] == 1)
        requested = next(device for device in devices if device["id"] == 2)

        audio_engine.device_id = previous["id"]
        audio_engine.device_key = previous["key"]
        audio_engine.is_running = True

        def fake_stop():
            audio_engine.is_running = False

        def fake_start():
            audio_engine.is_running = audio_engine.device_id == previous["id"]

        monkeypatch.setattr(audio_engine, "stop", fake_stop)
        monkeypatch.setattr(audio_engine, "start", fake_start)

        audio_engine.set_device(requested["key"])

        assert audio_engine.device_id == previous["id"]
        assert audio_engine.device_key == previous["key"]
        assert audio_engine.is_running is True
        assert audio_engine.settings.get_setting("audio_input_device") is None

    def test_dynamic_system_default_opens_stream_without_pinning_device_id(
        self, audio_engine, monkeypatch
    ):
        device_info = {
            "name": "Current OS Default",
            "hostapi": 1,
            "default_samplerate": 48000,
            "max_input_channels": 2,
        }

        def query_devices(*args, **kwargs):
            if kwargs.get("kind") == "input":
                return device_info
            if args:
                return device_info
            return []

        monkeypatch.setattr("dsp.audio_engine.sd.query_devices", query_devices)
        stream = MagicMock()
        monkeypatch.setattr("dsp.audio_engine.sd.InputStream", lambda **kwargs: stream)

        audio_engine.start()

        try:
            assert audio_engine.is_running is True
            assert audio_engine.device_id is None
            assert stream.start.call_count == 1
        finally:
            audio_engine.stop()

    def test_system_default_route_is_separate_from_direct_endpoints(self, audio_engine):
        devices = audio_engine.get_input_devices()
        default_route = audio_engine.get_system_default_input_route()

        assert devices[0]["id"] == 1
        assert devices[0]["is_default"] is True
        assert default_route["key"] == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY
        assert default_route["id"] is None
        assert default_route["is_system_default"] is True
        assert audio_engine.device_id is None
        assert audio_engine.device_key == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY

    def test_marks_only_the_system_default_device(self, audio_engine):
        devices = audio_engine.get_input_devices()

        default_devices = [device for device in devices if device["is_default"]]

        assert len(default_devices) == 1
        assert default_devices[0]["id"] == 1

    def test_uses_first_input_when_system_default_is_unavailable(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.default.device",
            [-1, -1],
        )

        devices = audio_engine.get_input_devices()
        audio_engine.settings.settings.clear()
        audio_engine._initialize_input_device()

        assert devices
        assert audio_engine.device_id == devices[0]["id"]

    def test_restores_saved_device(self, audio_engine):
        devices = audio_engine.get_input_devices()
        saved_device = next(device for device in devices if device["id"] == 2)

        audio_engine.settings.set_setting(
            "audio_input_device",
            saved_device["key"],
        )

        audio_engine._initialize_input_device()

        assert audio_engine.device_key == saved_device["key"]
        assert audio_engine.device_id == saved_device["id"]

    def test_falls_back_to_system_default_when_saved_device_is_missing(
        self, audio_engine
    ):
        audio_engine.settings.set_setting(
            "audio_input_device",
            "Missing API|Disconnected Device|2ch",
        )

        audio_engine._initialize_input_device()

        assert audio_engine.device_id is None
        assert audio_engine.device_key == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY

    def test_selecting_system_default_persists_dynamic_route(
        self, audio_engine, monkeypatch
    ):
        audio_engine.device_id = 2
        audio_engine.device_key = "Windows WASAPI|Multichannel Audio Interface|6ch"
        audio_engine.is_running = True
        monkeypatch.setattr(
            audio_engine, "stop", lambda: setattr(audio_engine, "is_running", False)
        )
        monkeypatch.setattr(
            audio_engine, "start", lambda: setattr(audio_engine, "is_running", True)
        )

        audio_engine.set_device(AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY)

        assert audio_engine.device_id is None
        assert audio_engine.device_key == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY
        assert audio_engine.is_running is True
        assert audio_engine.settings.get_setting("audio_input_device") == (
            AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY
        )

    def test_restores_saved_dynamic_system_default_route(self, audio_engine):
        audio_engine.settings.set_setting(
            "audio_input_device", AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY
        )

        audio_engine._initialize_input_device()

        assert audio_engine.device_id is None
        assert audio_engine.device_key == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY

    def test_persists_selected_device(self, audio_engine, monkeypatch):
        devices = audio_engine.get_input_devices()
        selected_device = next(device for device in devices if device["id"] == 2)

        mock_stop = MagicMock()
        mock_start = MagicMock()

        monkeypatch.setattr(audio_engine, "stop", mock_stop)
        monkeypatch.setattr(audio_engine, "start", mock_start)
        audio_engine.is_running = True

        audio_engine.set_device(selected_device["key"])

        assert (
            audio_engine.settings.get_setting("audio_input_device")
            == selected_device["key"]
        )

        assert audio_engine.device_id == selected_device["id"]
        assert audio_engine.device_key == selected_device["key"]

        mock_stop.assert_called_once()
        mock_start.assert_called_once()


class TestAudioStreamLifecycle:
    def test_prefers_48000_hz_over_device_native_rate(self, audio_engine, monkeypatch):
        mock_stream = MagicMock()

        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "default_samplerate": 44100,
                "hostapi": 0,
                "max_input_channels": 2,
            },
        )

        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            lambda **kwargs: mock_stream,
        )

        audio_engine.start()

        try:
            assert audio_engine.is_running is True
            assert audio_engine.sample_rate == 48000
            assert audio_engine.vocal_analyzer.sample_rate == 48000
            assert audio_engine.stream is mock_stream
            mock_stream.start.assert_called_once()
        finally:
            audio_engine.stop()

        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()

    def test_falls_back_to_native_rate_when_48000_is_unsupported(
        self, audio_engine, monkeypatch
    ):
        streams = []

        def create_stream(**kwargs):
            stream = MagicMock()
            streams.append((kwargs, stream))

            if kwargs["samplerate"] == 48000:
                raise RuntimeError("48 kHz is unsupported by this device")

            return stream

        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "default_samplerate": 44100,
                "hostapi": 0,
                "max_input_channels": 2,
            },
        )

        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            create_stream,
        )

        audio_engine.start()

        try:
            assert len(streams) == 3
            assert [item[0]["samplerate"] for item in streams] == [
                48000,
                48000,
                44100,
            ]
            assert [item[0]["channels"] for item in streams] == [1, 2, 1]

            assert audio_engine.sample_rate == 44100
            assert audio_engine.vocal_analyzer.sample_rate == 44100
            assert audio_engine.stream is streams[2][1]
            streams[2][1].start.assert_called_once()
        finally:
            audio_engine.stop()

    def test_closes_failed_stream_before_fallback(self, audio_engine, monkeypatch):
        streams = []

        def create_stream(**kwargs):
            stream = MagicMock()
            streams.append(stream)

            if len(streams) == 1:
                stream.start.side_effect = RuntimeError("First stream failed to start")

            return stream

        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "default_samplerate": 44100,
                "hostapi": 0,
                "max_input_channels": 2,
            },
        )

        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            create_stream,
        )

        audio_engine.start()

        try:
            assert len(streams) == 2

            streams[0].start.assert_called_once()
            streams[0].close.assert_called_once()

            streams[1].start.assert_called_once()

            assert audio_engine.stream is streams[1]
            assert audio_engine.sample_rate == 48000

        finally:
            audio_engine.stop()

    def test_generic_asio_device_uses_selected_mono_channel(
        self, audio_engine, monkeypatch
    ):
        device_info = {
            "name": "Generic USB Interface ASIO",
            "hostapi": 2,
            "default_samplerate": 48000,
            "max_input_channels": 4,
        }
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: device_info,
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        settings_factory = MagicMock()
        monkeypatch.setattr("dsp.audio_engine.sd.AsioSettings", settings_factory)
        mock_stream = MagicMock()
        stream_factory = MagicMock(return_value=mock_stream)
        monkeypatch.setattr("dsp.audio_engine.sd.InputStream", stream_factory)

        audio_engine.device_id = 13
        audio_engine.asio_input_channels = [2]
        audio_engine.start()

        try:
            settings_factory.assert_called_once_with(channel_selectors=[2])
            assert stream_factory.call_args.kwargs["channels"] == 1
            assert (
                stream_factory.call_args.kwargs["extra_settings"]
                is settings_factory.return_value
            )
        finally:
            audio_engine.stop()

    def test_generic_asio_device_uses_arbitrary_stereo_pair(
        self, audio_engine, monkeypatch
    ):
        device_info = {
            "name": "Studio Interface ASIO",
            "hostapi": 2,
            "default_samplerate": 48000,
            "max_input_channels": 6,
        }
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: device_info,
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        settings_factory = MagicMock()
        monkeypatch.setattr("dsp.audio_engine.sd.AsioSettings", settings_factory)
        stream_factory = MagicMock(return_value=MagicMock())
        monkeypatch.setattr("dsp.audio_engine.sd.InputStream", stream_factory)

        audio_engine.device_id = 14
        audio_engine.asio_input_channels = [1, 4]
        audio_engine.start()

        try:
            settings_factory.assert_called_once_with(channel_selectors=[1, 4])
            assert stream_factory.call_args.kwargs["channels"] == 2
        finally:
            audio_engine.stop()

    def test_asio_channel_selection_is_persisted_per_device(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic ASIO Interface",
                "hostapi": 2,
                "default_samplerate": 48000,
                "max_input_channels": 8,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        audio_engine.device_id = 15
        audio_engine.device_key = "ASIO|Generic ASIO Interface|8ch"

        assert audio_engine.set_asio_input_channels([2, 5]) is True
        assert audio_engine.asio_input_channels == [2, 5]
        assert (
            audio_engine.settings.get_setting(
                "asio_input_channels:ASIO|Generic ASIO Interface|8ch"
            )
            == "2,5"
        )

        audio_engine.asio_input_channels = []
        audio_engine._load_asio_input_channels()
        assert audio_engine.asio_input_channels == [2, 5]

    def test_asio_channel_selection_rejects_invalid_routes(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic ASIO Interface",
                "hostapi": 2,
                "default_samplerate": 48000,
                "max_input_channels": 4,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        audio_engine.device_id = 15

        for invalid in ([], [0, 1, 2], [1, 1], [-1], [4]):
            with pytest.raises(ValueError):
                audio_engine.set_asio_input_channels(invalid)

    def test_generic_asio_device_defaults_to_first_stereo_pair(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic ASIO Interface",
                "hostapi": 2,
                "default_samplerate": 48000,
                "max_input_channels": 4,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        audio_engine.device_id = 15
        audio_engine.device_key = "ASIO|Generic ASIO Interface|4ch"
        audio_engine._load_asio_input_channels()
        assert audio_engine.asio_input_channels == [0, 1]

    def test_asio_options_include_each_mono_input_and_every_stereo_pair(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic ASIO Interface",
                "hostapi": 2,
                "default_samplerate": 48000,
                "max_input_channels": 3,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        audio_engine.device_id = 15
        options = audio_engine.get_asio_input_channel_options()
        assert options == [
            ("0", "Mono — Input 1"),
            ("1", "Mono — Input 2"),
            ("2", "Mono — Input 3"),
            ("0,1", "Stereo — Inputs 1 + 2"),
            ("0,2", "Stereo — Inputs 1 + 3"),
            ("1,2", "Stereo — Inputs 2 + 3"),
        ]

    def test_retries_with_more_channels_when_mono_is_unsupported(
        self, audio_engine, monkeypatch
    ):
        stream_attempts = []

        def create_stream(**kwargs):
            stream_attempts.append(kwargs)

            if kwargs["channels"] < 6:
                raise RuntimeError("Invalid number of channels")

            return MagicMock()

        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "default_samplerate": 48000,
                "max_input_channels": 6,
            },
        )

        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            create_stream,
        )

        audio_engine.start()

        try:
            assert audio_engine.is_running is True
            assert audio_engine.sample_rate == 48000
            assert audio_engine.stream is not None

            assert [attempt["channels"] for attempt in stream_attempts] == [
                1,
                2,
                3,
                4,
                5,
                6,
            ]

            assert all(attempt["samplerate"] == 48000 for attempt in stream_attempts)

            audio_engine.stream.start.assert_called_once()

        finally:
            audio_engine.stop()

    def test_stops_cleanly_when_already_stopped(self, audio_engine):
        audio_engine.stop()

        assert audio_engine.is_running is False
        assert audio_engine.stream is None
        assert audio_engine._dsp_thread is None

    def test_does_not_start_duplicate_stream(self, audio_engine, monkeypatch):
        mock_stream = MagicMock()

        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "default_samplerate": 44100,
                "hostapi": 0,
                "max_input_channels": 2,
            },
        )

        mock_factory = MagicMock(return_value=mock_stream)

        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            mock_factory,
        )

        audio_engine.start()

        try:
            audio_engine.start()

            assert mock_factory.call_count == 1
            mock_stream.start.assert_called_once()
        finally:
            audio_engine.stop()

    def test_shuts_down_worker_when_all_stream_attempts_fail(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "default_samplerate": 44100,
                "hostapi": 0,
                "max_input_channels": 2,
            },
        )

        mock_stream = MagicMock()
        mock_stream.start.side_effect = RuntimeError("Device unavailable")

        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            lambda **kwargs: mock_stream,
        )

        audio_engine.start()

        assert audio_engine.is_running is False
        assert audio_engine.stream is None
        assert audio_engine._dsp_thread is None
        assert audio_engine._dsp_stop_event.is_set()

        assert mock_stream.start.call_count == 4
        assert mock_stream.close.call_count == 4


class TestAudioCallback:
    def test_ignores_audio_when_engine_is_stopped(self, audio_engine):
        audio_data = np.ones((512, 1), dtype=np.float32)

        audio_engine.is_running = False
        audio_engine._audio_callback(audio_data, 512, None, None)

        assert audio_engine._audio_queue.empty()

    def test_queues_copy_of_mono_audio(self, audio_engine):
        audio_data = np.ones((512, 1), dtype=np.float32)

        audio_engine.is_running = True
        audio_engine._audio_callback(audio_data, 512, None, None)

        queued_audio = audio_engine._audio_queue.get_nowait()

        np.testing.assert_array_equal(queued_audio, audio_data[:, 0])
        assert queued_audio.ndim == 1
        assert not np.shares_memory(queued_audio, audio_data)

    def test_drops_oldest_block_when_queue_is_full(self, audio_engine):
        audio_engine.is_running = True

        oldest = np.full(512, 1.0, dtype=np.float32)
        second = np.full(512, 2.0, dtype=np.float32)
        third = np.full(512, 3.0, dtype=np.float32)
        fourth = np.full(512, 4.0, dtype=np.float32)
        incoming = np.full((512, 1), 5.0, dtype=np.float32)

        audio_engine._audio_queue.put_nowait(oldest)
        audio_engine._audio_queue.put_nowait(second)
        audio_engine._audio_queue.put_nowait(third)
        audio_engine._audio_queue.put_nowait(fourth)

        assert audio_engine._audio_queue.full()

        audio_engine._audio_callback(incoming, 512, None, None)

        assert audio_engine._audio_queue.qsize() == 4

        blocks = [audio_engine._audio_queue.get_nowait() for _ in range(4)]

        np.testing.assert_array_equal(blocks[0], second)
        np.testing.assert_array_equal(blocks[1], third)
        np.testing.assert_array_equal(blocks[2], fourth)
        np.testing.assert_array_equal(blocks[3], incoming[:, 0])

    def test_handles_callback_exceptions(self, audio_engine, caplog):
        audio_engine.is_running = True

        class InvalidAudio:
            def __array__(self, dtype=None):
                raise RuntimeError("Simulated audio error")

        audio_engine._audio_callback(InvalidAudio(), 512, None, None)

        assert "Audio callback error" in caplog.text
        assert "Simulated audio error" in caplog.text
        assert audio_engine.is_running is True


class TestAudioCallbackChannelSelection:
    def test_uses_only_first_selected_input_channel(self, audio_engine):
        audio_engine.is_running = True
        guitar = np.array([0.2, -0.4, 0.6], dtype=np.float32)
        unrelated_input = np.array([0.8, 0.1, -0.7], dtype=np.float32)
        captured = np.column_stack((guitar, unrelated_input))

        audio_engine._audio_callback(captured, 3, None, None)

        result = audio_engine._audio_queue.get_nowait()
        np.testing.assert_array_equal(result, guitar)
        assert result.dtype == np.float32
        assert result.ndim == 1
        assert not np.shares_memory(result, captured)

    def test_asio_stereo_uses_first_channel_when_second_is_silent(self, audio_engine):
        audio_engine.is_running = True
        audio_engine._asio_stereo_input = True
        audio_engine._callback_channel_indices = (0, 1)
        left = np.array([0.2, -0.4, 0.6], dtype=np.float32)
        right = np.zeros(3, dtype=np.float32)
        captured = np.column_stack((left, right))

        audio_engine._audio_callback(captured, 3, None, None)

        result = audio_engine._audio_queue.get_nowait()
        np.testing.assert_allclose(result, left / 2)
        assert result.dtype == np.float32

    def test_asio_stereo_uses_second_channel_when_first_is_silent(self, audio_engine):
        audio_engine.is_running = True
        audio_engine._asio_stereo_input = True
        audio_engine._callback_channel_indices = (0, 1)
        left = np.zeros(3, dtype=np.float32)
        right = np.array([0.8, 0.2, -0.6], dtype=np.float32)
        captured = np.column_stack((left, right))

        audio_engine._audio_callback(captured, 3, None, None)

        result = audio_engine._audio_queue.get_nowait()
        np.testing.assert_allclose(result, right / 2)
        assert result.dtype == np.float32

    def test_asio_stereo_averages_both_selected_channels(self, audio_engine):
        audio_engine.is_running = True
        audio_engine._asio_stereo_input = True
        audio_engine._callback_channel_indices = (0, 1)
        left = np.array([0.2, -0.4, 0.6], dtype=np.float32)
        right = np.array([0.8, 0.2, -0.6], dtype=np.float32)
        captured = np.column_stack((left, right))

        audio_engine._audio_callback(captured, 3, None, None)

        result = audio_engine._audio_queue.get_nowait()
        np.testing.assert_allclose(result, (left + right) / 2)
        assert result.dtype == np.float32
        assert result.ndim == 1
        assert not np.shares_memory(result, captured)

    def test_preserves_single_channel_input(self, audio_engine):
        audio_engine.is_running = True
        mono = np.array([0.1, -0.3, 0.5], dtype=np.float32)

        audio_engine._audio_callback(mono.reshape(-1, 1), 3, None, None)

        result = audio_engine._audio_queue.get_nowait()
        np.testing.assert_array_equal(result, mono)


class TestDSPWorkerProcessing:
    def test_updates_rolling_buffer_with_small_audio_block(self, audio_engine):
        audio_block = np.array([1.0, 2.0, 3.0], dtype=np.float32)

        audio_engine._audio_queue.put_nowait(audio_block)
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        np.testing.assert_array_equal(
            audio_engine._pcm_buffer[-3:],
            audio_block,
        )

        np.testing.assert_array_equal(
            audio_engine._pcm_buffer[:-3],
            np.zeros(4093, dtype=np.float32),
        )

    def test_replaces_buffer_with_last_4096_samples_of_large_block(self, audio_engine):
        audio_block = np.arange(5000, dtype=np.float32)

        audio_engine._audio_queue.put_nowait(audio_block)
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        np.testing.assert_array_equal(
            audio_engine._pcm_buffer,
            audio_block[-4096:],
        )

    def test_processes_audio_through_pitch_tracker_and_chromagram(
        self, audio_engine, monkeypatch
    ):
        from unittest.mock import MagicMock

        audio_block = np.ones(2048, dtype=np.float32)

        mock_pitch = LivePitch(
            note_name="C",
            pitch_class=0,
            frequency=261.63,
            is_silent=False,
            is_in_tune=True,
        )

        mock_pitch_tracker = MagicMock()
        mock_pitch_tracker.process_frame.return_value = mock_pitch

        mock_chroma = MagicMock()
        mock_chroma.process_frame.return_value = (
            {0, 4, 7},
            np.zeros(12, dtype=np.float32),
        )

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            mock_pitch_tracker.process_frame,
        )
        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            mock_chroma.process_frame,
        )

        audio_engine._audio_queue.put_nowait(audio_block)
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        mock_pitch_tracker.process_frame.assert_called_once()
        mock_chroma.process_frame.assert_called_once()

        np.testing.assert_array_equal(
            mock_pitch_tracker.process_frame.call_args[0][0],
            audio_engine._pcm_buffer,
        )

        assert audio_engine.get_active_strum_pcs() == {0, 4, 7}

    def test_records_in_tune_pitch_class_in_arpeggio_history(
        self, audio_engine, monkeypatch
    ):
        from unittest.mock import MagicMock

        mock_pitch = LivePitch(
            note_name="C",
            pitch_class=0,
            frequency=261.63,
            is_silent=False,
            is_in_tune=True,
        )

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=mock_pitch),
        )

        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        assert audio_engine.get_accumulated_arpeggio_pcs() == {0}

    @pytest.mark.parametrize(
        "cents, expected",
        [
            (10.0, True),
            (11.0, True),
            (12.0, True),
            (13.0, False),
            (-10.0, True),
            (-11.0, True),
            (-12.0, True),
            (-13.0, False),
        ],
    )
    def test_arpeggio_history_uses_trainer_pitch_tolerance(
        self, audio_engine, monkeypatch, cents, expected
    ):
        mock_pitch = LivePitch(
            note_name="C",
            pitch_class=0,
            frequency=261.63,
            cents_deviation=cents,
            is_silent=False,
            is_in_tune=abs(cents) <= 10.0,
        )

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=mock_pitch),
        )

        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        detected = 0 in audio_engine.get_accumulated_arpeggio_pcs()
        assert detected is expected

    @pytest.mark.parametrize(
        "pitch",
        [
            LivePitch(
                pitch_class=0,
                is_silent=True,
                is_in_tune=True,
            ),
            LivePitch(
                pitch_class=4,
                cents_deviation=13.0,
                is_silent=False,
                is_in_tune=False,
            ),
            LivePitch(
                pitch_class=-1,
                is_silent=False,
                is_in_tune=True,
            ),
        ],
    )
    def test_does_not_record_invalid_arpeggio_pitches(
        self, audio_engine, monkeypatch, pitch
    ):
        from unittest.mock import MagicMock

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=pitch),
        )

        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        assert audio_engine.get_accumulated_arpeggio_pcs() == set()

    def test_expires_arpeggio_history_after_2_5_seconds(
        self, audio_engine, monkeypatch
    ):
        from unittest.mock import MagicMock

        mock_pitch = LivePitch(
            pitch_class=0,
            is_silent=False,
            is_in_tune=True,
        )

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=mock_pitch),
        )

        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )

        monkeypatch.setattr(
            "dsp.audio_engine.time.time",
            lambda: 100.0,
        )

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._dsp_stop_event.set()

        audio_engine._process_audio_queue()

        assert audio_engine.get_accumulated_arpeggio_pcs() == {0}

        audio_engine._arpeggio_history.append((4, 97.0))

        assert audio_engine.get_accumulated_arpeggio_pcs() == {0}

    def test_dispatches_pitch_to_ui_page(self, audio_engine):
        from types import SimpleNamespace

        mock_pitch = LivePitch(
            note_name="E",
            pitch_class=4,
            frequency=329.63,
            is_silent=False,
            is_in_tune=True,
        )

        class FakeLoop:
            def call_soon_threadsafe(self, callback, *args):
                self.callback = callback
                self.args = args

        loop = FakeLoop()
        page = SimpleNamespace(
            session=SimpleNamespace(connection=SimpleNamespace(loop=loop))
        )
        audio_engine.set_ui_page(page)

        audio_engine._dispatch_live_pitch(mock_pitch)

        assert loop.callback == audio_engine._schedule_live_pitch
        assert loop.args == (page, mock_pitch)

    def test_dispatch_queues_async_pitch_publication_on_event_loop(
        self, audio_engine, monkeypatch
    ):
        import asyncio
        from types import SimpleNamespace
        from unittest.mock import AsyncMock

        pitch = LivePitch(
            note_name="E",
            pitch_class=4,
            frequency=329.63,
            is_silent=False,
            is_in_tune=True,
        )

        class FakeLoop:
            def __init__(self):
                self.callback = None
                self.args = None

            def call_soon_threadsafe(self, callback, *args):
                self.callback = callback
                self.args = args

        loop = FakeLoop()
        page = SimpleNamespace(
            session=SimpleNamespace(connection=SimpleNamespace(loop=loop))
        )
        audio_engine.set_ui_page(page)

        publish = AsyncMock()
        monkeypatch.setattr(audio_engine, "_publish_live_pitch", publish)

        scheduled = []
        monkeypatch.setattr(
            "dsp.audio_engine.asyncio.create_task",
            lambda coroutine: scheduled.append(coroutine),
        )

        audio_engine._dispatch_live_pitch(pitch)

        assert loop.callback == audio_engine._schedule_live_pitch
        assert loop.args == (page, pitch)
        publish.assert_not_called()
        assert scheduled == []

        loop.callback(*loop.args)

        publish.assert_called_once_with(pitch)
        assert len(scheduled) == 1
        asyncio.run(scheduled[0])
        publish.assert_awaited_once_with(pitch)

    def test_detaches_page_when_event_loop_is_closed(self, audio_engine):
        from types import SimpleNamespace

        class ClosedLoop:
            def call_soon_threadsafe(self, _callback, *_args):
                raise RuntimeError("Event loop is closed")

        page = SimpleNamespace(
            session=SimpleNamespace(connection=SimpleNamespace(loop=ClosedLoop()))
        )
        audio_engine.set_ui_page(page)

        audio_engine._dispatch_live_pitch(
            LivePitch(
                note_name="E",
                pitch_class=4,
                frequency=329.63,
                is_silent=False,
                is_in_tune=True,
            )
        )

        assert audio_engine._ui_page is None

    def test_skips_queued_pitch_update_after_page_detaches(
        self, audio_engine, monkeypatch
    ):
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        pitch = LivePitch(
            note_name="E",
            pitch_class=4,
            frequency=329.63,
            is_silent=False,
            is_in_tune=True,
        )

        class FakeLoop:
            def call_soon_threadsafe(self, callback, *args):
                self.callback = callback
                self.args = args

        loop = FakeLoop()
        page = SimpleNamespace(
            session=SimpleNamespace(connection=SimpleNamespace(loop=loop))
        )
        audio_engine.set_ui_page(page)

        publish = MagicMock()
        monkeypatch.setattr(audio_engine, "_publish_live_pitch", publish)

        audio_engine._dispatch_live_pitch(pitch)
        audio_engine.set_ui_page(None)
        loop.callback(*loop.args)

        publish.assert_not_called()

    def test_throttles_ui_dispatch_to_20_hz(self, audio_engine, monkeypatch):
        from unittest.mock import MagicMock

        mock_pitch = LivePitch(
            note_name="E",
            pitch_class=4,
            frequency=329.63,
            is_silent=False,
            is_in_tune=True,
        )

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=mock_pitch),
        )

        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )

        dispatch_mock = MagicMock()

        monkeypatch.setattr(
            audio_engine,
            "_dispatch_live_pitch",
            dispatch_mock,
        )

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))

        class FakeStopEvent:
            def __init__(self):
                self.calls = 0

            def is_set(self):
                self.calls += 1
                return self.calls >= 7

            def set(self):
                pass

        audio_engine._dsp_stop_event = FakeStopEvent()

        monkeypatch.setattr(
            "dsp.audio_engine.time.time",
            MagicMock(side_effect=[1.00, 1.01, 1.06]),
        )

        audio_engine._process_audio_queue()

        assert dispatch_mock.call_count == 2

    def test_skips_ui_dispatch_when_page_is_none(self, audio_engine, monkeypatch):
        from unittest.mock import MagicMock

        mock_pitch = LivePitch(
            note_name="E",
            pitch_class=4,
            frequency=329.63,
            is_silent=False,
            is_in_tune=True,
        )

        pitch_mock = MagicMock(return_value=mock_pitch)

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            pitch_mock,
        )

        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )

        audio_engine._ui_page = None

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))

        audio_engine._dsp_stop_event.set()
        audio_engine._process_audio_queue()

        pitch_mock.assert_called_once()
        assert audio_engine._last_ui_notify_time > 0

    def test_detaches_destroyed_flet_page(self, audio_engine, monkeypatch):
        class DestroyedPage:
            def run_task(self, _handler, *args):
                raise RuntimeError("The Flet page is already closed.")

        page = DestroyedPage()
        audio_engine.set_ui_page(page)

        audio_engine._dispatch_live_pitch(
            LivePitch(
                note_name="E",
                pitch_class=4,
                frequency=329.63,
                is_silent=False,
                is_in_tune=True,
            )
        )

        assert audio_engine._ui_page is None

    def test_detaches_page_when_task_scheduling_fails(self, audio_engine):
        from types import SimpleNamespace

        class FailingLoop:
            def call_soon_threadsafe(self, _callback, *_args):
                raise RuntimeError("Page is closing.")

        page = SimpleNamespace(
            session=SimpleNamespace(connection=SimpleNamespace(loop=FailingLoop()))
        )
        audio_engine.set_ui_page(page)

        audio_engine._dispatch_live_pitch(
            LivePitch(
                note_name="E",
                pitch_class=4,
                frequency=329.63,
                is_silent=False,
                is_in_tune=True,
            )
        )

        assert audio_engine._ui_page is None

    def test_publish_live_pitch_uses_injected_publisher(self, audio_engine):
        import asyncio
        from unittest.mock import MagicMock

        mock_pitch = LivePitch(
            note_name="G",
            pitch_class=7,
            frequency=392.0,
            is_silent=False,
            is_in_tune=True,
        )

        publisher = MagicMock()
        audio_engine._live_pitch_publisher = publisher

        asyncio.run(audio_engine._publish_live_pitch(mock_pitch))

        publisher.assert_called_once_with(mock_pitch)

    def test_get_active_strum_pcs_returns_copy(self, audio_engine):
        audio_engine._active_strum_pcs = {0, 4, 7}

        result = audio_engine.get_active_strum_pcs()

        assert result == {0, 4, 7}
        assert result is not audio_engine._active_strum_pcs

        result.add(9)

        assert audio_engine._active_strum_pcs == {0, 4, 7}

    def test_get_accumulated_arpeggio_pcs_filters_expired_entries(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.time.time",
            lambda: 100.0,
        )

        audio_engine._arpeggio_history = [
            (0, 99.0),
            (4, 98.0),
            (7, 97.5),
            (9, 97.4),
        ]

        result = audio_engine.get_accumulated_arpeggio_pcs()

        assert result == {0, 4, 7}
        assert len(audio_engine._arpeggio_history) == 4

    def test_clear_arpeggio_buffer_clears_all_arpeggio_state(self, audio_engine):
        audio_engine._arpeggio_history = [
            (0, 99.0),
            (4, 99.5),
            (7, 99.8),
        ]
        audio_engine._active_strum_pcs = {2, 5, 9}

        audio_engine.chroma_analyzer.clear = MagicMock()

        audio_engine.clear_arpeggio_buffer()

        assert audio_engine._arpeggio_history == []
        assert audio_engine._active_strum_pcs == set()
        audio_engine.chroma_analyzer.clear.assert_called_once()


def test_start_clears_audio_history_from_previous_stream(audio_engine, monkeypatch):
    from unittest.mock import MagicMock

    audio_engine._arpeggio_history = [
        (0, 100.0),
        (4, 100.1),
    ]
    audio_engine._active_strum_pcs = {0, 4, 7}
    audio_engine.chroma_analyzer._history.append(np.ones(12, dtype=np.float32))

    mock_stream = MagicMock()
    monkeypatch.setattr(
        "dsp.audio_engine.sd.query_devices",
        lambda *args, **kwargs: {
            "default_samplerate": 48000,
            "hostapi": 0,
            "max_input_channels": 2,
        },
    )
    monkeypatch.setattr(
        "dsp.audio_engine.sd.InputStream",
        lambda **kwargs: mock_stream,
    )

    audio_engine.start()

    try:
        assert audio_engine._arpeggio_history == []
        assert audio_engine._active_strum_pcs == set()
        assert len(audio_engine.chroma_analyzer._history) == 0
    finally:
        audio_engine.stop()


def test_audio_stream_is_closed_even_if_stop_raises(audio_engine):
    from unittest.mock import MagicMock

    mock_stream = MagicMock()
    mock_stream.stop.side_effect = RuntimeError("PortAudio stop failed")
    audio_engine.stream = mock_stream
    audio_engine.is_running = True

    audio_engine.stop()

    mock_stream.stop.assert_called_once()
    mock_stream.close.assert_called_once()
    assert audio_engine.stream is None
    assert audio_engine.is_running is False


def test_start_refuses_to_create_second_dsp_worker_if_previous_is_alive(
    audio_engine,
):
    class StuckWorker:
        def __init__(self):
            self.join_calls = []

        def is_alive(self):
            return True

        def join(self, timeout=None):
            self.join_calls.append(timeout)

    previous_worker = StuckWorker()
    audio_engine._dsp_thread = previous_worker

    audio_engine.start()

    assert audio_engine._dsp_thread is previous_worker
    assert previous_worker.join_calls == [3.0]
    assert audio_engine.is_running is False


class TestGenericChannelSelectionRegressionCoverage:
    def test_wasapi_opens_capture_prefix_for_selected_physical_channel(
        self, audio_engine, monkeypatch
    ):
        device_info = {
            "name": "Generic Multichannel Interface",
            "hostapi": 1,
            "default_samplerate": 48000,
            "max_input_channels": 6,
        }
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: device_info,
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "MME"}, {"name": "Windows WASAPI"}],
        )
        stream = MagicMock()
        stream_factory = MagicMock(return_value=stream)
        monkeypatch.setattr("dsp.audio_engine.sd.InputStream", stream_factory)
        audio_engine.device_id = 12
        audio_engine.device_key = "Windows WASAPI|Generic Multichannel Interface|6ch"
        audio_engine.input_channels = [2]

        audio_engine.start()

        try:
            kwargs = stream_factory.call_args.kwargs
            assert kwargs["channels"] == 3
            assert "extra_settings" not in kwargs
            assert audio_engine._callback_channel_indices == (2,)
            assert audio_engine._input_route_strategy == "software-channel-extraction"
            stream.start.assert_called_once()
        finally:
            audio_engine.stop()

    def test_generic_channel_selection_persists_and_restarts_active_stream(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic Multichannel Interface",
                "hostapi": 1,
                "default_samplerate": 48000,
                "max_input_channels": 6,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [{"name": "MME"}, {"name": "Windows WASAPI"}],
        )
        audio_engine.device_id = 12
        audio_engine.device_key = "Windows WASAPI|Generic Multichannel Interface|6ch"
        audio_engine.input_channels = [0]
        audio_engine.is_running = True
        stop = MagicMock(side_effect=lambda: setattr(audio_engine, "is_running", False))
        restart = MagicMock(
            side_effect=lambda: setattr(audio_engine, "is_running", True)
        )
        monkeypatch.setattr(audio_engine, "stop", stop)
        monkeypatch.setattr(audio_engine, "start", restart)

        assert audio_engine.set_input_channels([2, 4]) is True

        stop.assert_called_once()
        restart.assert_called_once()
        assert audio_engine.input_channels == [2, 4]
        assert (
            audio_engine.settings.get_setting(
                "audio_input_channels:Windows WASAPI|Generic Multichannel Interface|6ch"
            )
            == "2,4"
        )

    def test_callback_routes_selected_nonzero_physical_channel(self, audio_engine):
        audio_engine.is_running = True
        audio_engine._callback_channel_indices = (2,)
        captured = np.column_stack(
            (
                np.full(4, 110.0, dtype=np.float32),
                np.full(4, 220.0, dtype=np.float32),
                np.full(4, 330.0, dtype=np.float32),
            )
        )

        audio_engine._audio_callback(captured, 4, None, None)

        result = audio_engine._audio_queue.get_nowait()
        np.testing.assert_array_equal(result, np.full(4, 330.0, dtype=np.float32))


class TestASIOConfigurationRegressionCoverage:
    @pytest.mark.parametrize(
        ("selectors", "expected_stereo"),
        [([2, 4], True), ([2], False)],
    )
    def test_start_enables_stereo_downmix_only_for_asio_pairs(
        self, audio_engine, monkeypatch, selectors, expected_stereo
    ):
        device_info = {
            "name": "Generic ASIO Interface",
            "hostapi": 2,
            "default_samplerate": 48000,
            "max_input_channels": 6,
        }
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: device_info,
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.AsioSettings",
            lambda **kwargs: object(),
        )
        stream = MagicMock()
        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            lambda **kwargs: stream,
        )
        audio_engine.device_id = 12
        audio_engine.asio_input_channels = selectors

        audio_engine.start()

        try:
            assert audio_engine.is_running is True
            assert audio_engine._asio_stereo_input is expected_stereo
            assert stream.start.call_count == 1
        finally:
            audio_engine.stop()

    def test_switching_asio_channels_restarts_active_stream_and_persists(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic ASIO Interface",
                "hostapi": 2,
                "default_samplerate": 48000,
                "max_input_channels": 4,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        audio_engine.device_id = 12
        audio_engine.device_key = "ASIO|Generic ASIO Interface|4ch"
        audio_engine.asio_input_channels = [0, 1]
        audio_engine.is_running = True
        stop = MagicMock(side_effect=lambda: setattr(audio_engine, "is_running", False))
        selected_routes = []

        def restart():
            selected_routes.append(list(audio_engine.asio_input_channels))
            audio_engine.is_running = True

        monkeypatch.setattr(audio_engine, "stop", stop)
        monkeypatch.setattr(audio_engine, "start", restart)

        assert audio_engine.set_asio_input_channels([2, 3]) is True

        stop.assert_called_once()
        assert selected_routes == [[2, 3]]
        assert audio_engine.is_running is True
        assert audio_engine.asio_input_channels == [2, 3]
        assert (
            audio_engine.settings.get_setting(
                "asio_input_channels:ASIO|Generic ASIO Interface|4ch"
            )
            == "2,3"
        )

    def test_failed_asio_channel_restart_rolls_back_previous_route(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: {
                "name": "Generic ASIO Interface",
                "hostapi": 2,
                "default_samplerate": 48000,
                "max_input_channels": 4,
            },
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        audio_engine.device_id = 12
        audio_engine.device_key = "ASIO|Generic ASIO Interface|4ch"
        audio_engine.asio_input_channels = [0, 1]
        audio_engine.is_running = True
        attempted_routes = []

        def restart():
            attempted_routes.append(list(audio_engine.asio_input_channels))
            audio_engine.is_running = audio_engine.asio_input_channels == [0, 1]

        monkeypatch.setattr(
            audio_engine,
            "stop",
            lambda: setattr(audio_engine, "is_running", False),
        )
        monkeypatch.setattr(audio_engine, "start", restart)

        assert audio_engine.set_asio_input_channels([2, 3]) is False
        assert attempted_routes == [[2, 3], [0, 1]]
        assert audio_engine.asio_input_channels == [0, 1]
        assert audio_engine.is_running is True
        assert (
            audio_engine.settings.get_setting(
                "asio_input_channels:ASIO|Generic ASIO Interface|4ch"
            )
            is None
        )

    def test_wasapi_stream_uses_generic_setup_without_asio_settings(
        self, audio_engine, monkeypatch
    ):
        device_info = {
            "name": "Microphone Array",
            "hostapi": 1,
            "default_samplerate": 48000,
            "max_input_channels": 2,
        }
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: device_info,
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
            ],
        )
        asio_settings_factory = MagicMock()
        monkeypatch.setattr(
            "dsp.audio_engine.sd.AsioSettings",
            asio_settings_factory,
        )
        stream = MagicMock()
        stream_factory = MagicMock(return_value=stream)
        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            stream_factory,
        )

        audio_engine.device_id = 1
        audio_engine.start()

        try:
            stream_kwargs = stream_factory.call_args.kwargs
            assert stream_kwargs["device"] == 1
            assert stream_kwargs["samplerate"] == 48000
            assert stream_kwargs["channels"] == 1
            assert "extra_settings" not in stream_kwargs
            asio_settings_factory.assert_not_called()
            stream.start.assert_called_once()
        finally:
            audio_engine.stop()

    def test_asio_configuration_failure_leaves_engine_stopped(
        self, audio_engine, monkeypatch
    ):
        device_info = {
            "name": "Generic ASIO Interface",
            "hostapi": 2,
            "default_samplerate": 48000,
            "max_input_channels": 6,
        }
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_devices",
            lambda *args, **kwargs: device_info,
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.query_hostapis",
            lambda: [
                {"name": "MME"},
                {"name": "Windows WASAPI"},
                {"name": "ASIO"},
            ],
        )
        monkeypatch.setattr(
            "dsp.audio_engine.sd.AsioSettings",
            MagicMock(side_effect=RuntimeError("ASIO setup unavailable")),
        )
        stream_factory = MagicMock()
        monkeypatch.setattr(
            "dsp.audio_engine.sd.InputStream",
            stream_factory,
        )

        audio_engine.device_id = 12
        audio_engine.start()

        assert audio_engine.is_running is False
        assert audio_engine.stream is None
        assert audio_engine._dsp_thread is None
        stream_factory.assert_not_called()


def test_device_discovery_does_not_print_device_lists(audio_engine, capsys):
    """Routine device discovery should not fill the terminal with device details."""
    audio_engine.get_input_devices(show_all=True)

    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == ""



def test_vocal_listener_receives_results_from_the_shared_dsp_worker(
    audio_engine, monkeypatch
):
    import threading

    from domain.vocal_analysis_data import VocalPitchAnalysis

    result = VocalPitchAnalysis(
        frequency=440.0,
        midi_number=69,
        note_name="A4",
        confidence=0.98,
        is_voiced=True,
    )
    mock_pitch = MagicMock(
        return_value=LivePitch(
            note_name="A",
            pitch_class=9,
            frequency=440.0,
            is_silent=False,
            is_in_tune=True,
        )
    )
    mock_chroma = MagicMock(
        return_value=({0, 4, 7}, np.zeros(12, dtype=np.float32))
    )
    monkeypatch.setattr(audio_engine.pitch_tracker, "process_frame", mock_pitch)
    monkeypatch.setattr(audio_engine.chroma_analyzer, "process_frame", mock_chroma)
    monkeypatch.setattr(
        audio_engine.vocal_analyzer,
        "analyze_frame",
        lambda *args, **kwargs: result,
    )
    received = []
    main_thread_id = threading.get_ident()
    audio_engine.set_vocal_analysis_listener(
        lambda analysis: received.append((analysis, threading.get_ident()))
    )
    with audio_engine._vocal_listener_lock:
        audio_engine._vocal_warmup_samples_remaining = 0
    audio_engine._audio_queue.put_nowait(np.ones(4096, dtype=np.float32))
    audio_engine._dsp_stop_event.set()

    worker = threading.Thread(target=audio_engine._process_audio_queue)
    worker.start()
    worker.join(timeout=2.0)

    assert not worker.is_alive()
    assert received == [(result, worker.ident)]
    assert received[0][1] != main_thread_id


def test_vocal_warmup_discards_queued_audio_before_delivering_fresh_window(
    audio_engine, monkeypatch
):
    from domain.vocal_analysis_data import VocalPitchAnalysis

    analyzed_buffers = []
    mock_pitch = MagicMock(
        return_value=LivePitch(
            note_name="A",
            pitch_class=9,
            frequency=440.0,
            is_silent=False,
            is_in_tune=True,
        )
    )
    mock_chroma = MagicMock(
        return_value=(set(), np.zeros(12, dtype=np.float32))
    )
    monkeypatch.setattr(audio_engine.pitch_tracker, "process_frame", mock_pitch)
    monkeypatch.setattr(audio_engine.chroma_analyzer, "process_frame", mock_chroma)

    def analyze_frame(buffer, **kwargs):
        analyzed_buffers.append(buffer.copy())
        return VocalPitchAnalysis(
            frequency=440.0,
            midi_number=69,
            note_name="A4",
            confidence=0.98,
            is_voiced=True,
        )

    monkeypatch.setattr(audio_engine.vocal_analyzer, "analyze_frame", analyze_frame)
    audio_engine._audio_queue.put_nowait(np.full(4096, -1.0, dtype=np.float32))
    audio_engine.set_vocal_analysis_listener(lambda _result: None)
    audio_engine._audio_queue.put_nowait(np.full(4096, 0.25, dtype=np.float32))
    audio_engine._audio_queue.put_nowait(np.full(4096, 0.50, dtype=np.float32))
    audio_engine._dsp_stop_event.set()

    audio_engine._process_audio_queue()

    assert len(analyzed_buffers) == 1
    np.testing.assert_allclose(analyzed_buffers[0], 0.50)


def test_missing_input_device_does_not_replace_current_route(
    audio_engine, monkeypatch
):
    audio_engine.device_id = 1
    audio_engine.device_key = "Windows WASAPI|Microphone Array|2ch"
    audio_engine.is_running = True
    stop = MagicMock()
    monkeypatch.setattr(audio_engine, "stop", stop)

    audio_engine.set_device("Missing API|Disconnected Microphone|2ch")

    assert audio_engine.device_id == 1
    assert audio_engine.device_key == "Windows WASAPI|Microphone Array|2ch"
    assert audio_engine.is_running is True
    stop.assert_not_called()


def test_stream_restart_rearms_vocal_warmup(audio_engine, monkeypatch):
    stream = MagicMock()
    monkeypatch.setattr(
        "dsp.audio_engine.sd.query_devices",
        lambda *args, **kwargs: {
            "default_samplerate": 48000,
            "hostapi": 0,
            "max_input_channels": 2,
        },
    )
    monkeypatch.setattr(
        "dsp.audio_engine.sd.InputStream",
        lambda **kwargs: stream,
    )
    audio_engine.set_vocal_analysis_listener(lambda _result: None)
    with audio_engine._vocal_listener_lock:
        audio_engine._vocal_warmup_samples_remaining = 0

    audio_engine.start()

    try:
        assert audio_engine.is_running is True
        assert audio_engine._vocal_warmup_samples_remaining >= 8192
    finally:
        audio_engine.stop()



def test_device_switch_preserves_listener_and_rearms_vocal_warmup(
    audio_engine, monkeypatch
):
    devices = audio_engine.get_input_devices(show_all=True)
    target = next(device for device in devices if device["id"] == 2)
    stream = MagicMock()
    monkeypatch.setattr(
        "dsp.audio_engine.sd.InputStream",
        lambda **kwargs: stream,
    )
    def listener(_result):
        return None

    audio_engine.set_vocal_analysis_listener(listener)
    with audio_engine._vocal_listener_lock:
        audio_engine._vocal_warmup_samples_remaining = 0
    audio_engine.is_running = True

    audio_engine.set_device(target["key"])

    assert audio_engine.device_id == target["id"]
    assert audio_engine._get_vocal_analysis_listener() is listener
    assert audio_engine._vocal_warmup_samples_remaining >= 8192
    assert stream.start.call_count == 1
