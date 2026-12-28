# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for backend-independent audio input configuration and routing."""

from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from dsp.audio.audio_config import AudioInputConfig
from dsp.audio.backend_capabilities import build_input_stream_configuration
from dsp.audio.channel_router import route_input_channels


class TestAudioInputConfig:
    def test_accepts_one_or_two_distinct_zero_based_channels(self):
        assert AudioInputConfig((0,)).channels == (0,)
        assert AudioInputConfig((2, 4)).channels == (2, 4)

    @pytest.mark.parametrize(
        "channels",
        [(), (0, 1, 2), (-1,), (1, 1), (True,), (1.5,)],
    )
    def test_rejects_invalid_channel_selections(self, channels):
        with pytest.raises((TypeError, ValueError)):
            AudioInputConfig(channels)

    def test_validates_selection_against_device_capability(self):
        AudioInputConfig((2, 4)).validate_for_device(5)
        with pytest.raises(ValueError, match="unavailable"):
            AudioInputConfig((2, 5)).validate_for_device(5)

    def test_round_trips_saved_channel_selection(self):
        config = AudioInputConfig((2, 4))
        assert config.serialize() == "2,4"
        assert AudioInputConfig.parse("2,4") == config

    @pytest.mark.parametrize("value", [None, "", "invalid", "1,1", "1,2,3", "-1"])
    def test_invalid_saved_values_are_ignored(self, value):
        assert AudioInputConfig.parse(value) is None


class TestChannelRouter:
    def test_extracts_selected_nonzero_mono_channel(self):
        captured = np.column_stack(
            [
                np.full(4, 110.0, dtype=np.float32),
                np.full(4, 220.0, dtype=np.float32),
                np.full(4, 330.0, dtype=np.float32),
                np.full(4, 440.0, dtype=np.float32),
            ]
        )

        result = route_input_channels(captured, (2,))

        np.testing.assert_array_equal(result, np.full(4, 330.0, dtype=np.float32))
        assert result.dtype == np.float32
        assert result.ndim == 1
        assert not np.shares_memory(result, captured)

    def test_downmixes_selected_nonadjacent_channels_only(self):
        captured = np.column_stack(
            [
                np.full(3, 100.0, dtype=np.float32),
                np.full(3, 200.0, dtype=np.float32),
                np.full(3, 300.0, dtype=np.float32),
                np.full(3, 400.0, dtype=np.float32),
                np.full(3, 500.0, dtype=np.float32),
            ]
        )

        result = route_input_channels(captured, (1, 4))

        np.testing.assert_array_equal(result, np.full(3, 350.0, dtype=np.float32))

    def test_native_mapping_uses_compact_callback_columns(self):
        captured = np.column_stack(
            [
                np.full(3, 300.0, dtype=np.float32),
                np.full(3, 500.0, dtype=np.float32),
            ]
        )

        result = route_input_channels(captured, (0, 1))

        np.testing.assert_array_equal(result, np.full(3, 400.0, dtype=np.float32))

    def test_preserves_one_dimensional_mono_input(self):
        mono = np.array([0.1, -0.2, 0.3], dtype=np.float64)

        result = route_input_channels(mono, (0,))

        np.testing.assert_array_equal(result, mono.astype(np.float32))
        assert result.dtype == np.float32

    def test_rejects_missing_selected_callback_channel(self):
        captured = np.zeros((16, 2), dtype=np.float32)

        with pytest.raises(ValueError, match="did not provide"):
            route_input_channels(captured, (2,))


class TestBackendInputConfiguration:
    def test_software_backend_captures_prefix_through_highest_selected_channel(self):
        backend = SimpleNamespace()

        channels, settings, callback_indices, strategy = (
            build_input_stream_configuration(backend, "Windows WASAPI", (2, 4))
        )

        assert channels == 5
        assert settings is None
        assert callback_indices == (2, 4)
        assert strategy == "software-channel-extraction"

    def test_asio_uses_native_channel_selectors(self):
        asio_settings = Mock(return_value=object())
        backend = SimpleNamespace(AsioSettings=asio_settings)

        channels, settings, callback_indices, strategy = (
            build_input_stream_configuration(backend, "ASIO", (2, 4))
        )

        assert channels == 2
        asio_settings.assert_called_once_with(channel_selectors=[2, 4])
        assert settings is asio_settings.return_value
        assert callback_indices == (0, 1)
        assert strategy == "native-asio"

    def test_core_audio_uses_native_channel_map(self):
        coreaudio_settings = Mock(return_value=object())
        backend = SimpleNamespace(CoreAudioSettings=coreaudio_settings)

        channels, settings, callback_indices, strategy = (
            build_input_stream_configuration(backend, "Core Audio", (1, 3))
        )

        assert channels == 2
        coreaudio_settings.assert_called_once_with(channel_map=[1, 3])
        assert settings is coreaudio_settings.return_value
        assert callback_indices == (0, 1)
        assert strategy == "native-coreaudio"
