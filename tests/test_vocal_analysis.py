# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
import numpy as np
import pytest

from dsp.vocal_analysis import VocalPitchAnalyzer


def make_tone(frequency: float, amplitude: float = 0.5) -> np.ndarray:
    sample_rate = 48000
    time_axis = np.arange(4096) / sample_rate
    return amplitude * np.sin(2 * np.pi * frequency * time_axis)


@pytest.mark.parametrize(
    "frequency",
    [65.4, 82.4, 110.0, 146.8, 196.0, 220.0, 329.6, 440.0, 659.3, 880.0, 1046.5],
)
def test_detects_fundamental_across_vocal_frequency_range(frequency):
    analyzer = VocalPitchAnalyzer()
    result = analyzer.analyze_frame(make_tone(frequency))

    assert result.is_voiced
    assert result.frequency == pytest.approx(frequency, rel=0.02)
    assert result.confidence >= 0.75
    assert result.midi_number >= 0
    assert result.note_name != "--"


def test_detects_fundamental_when_harmonics_are_present():
    sample_rate = 48000
    time_axis = np.arange(4096) / sample_rate
    frequency = 110.0
    signal = (
        0.25 * np.sin(2 * np.pi * frequency * time_axis)
        + 0.50 * np.sin(2 * np.pi * frequency * 2 * time_axis)
        + 0.30 * np.sin(2 * np.pi * frequency * 3 * time_axis)
        + 0.10 * np.sin(2 * np.pi * frequency * 4 * time_axis)
    )

    result = VocalPitchAnalyzer().analyze_frame(signal)

    assert result.is_voiced
    assert result.frequency == pytest.approx(frequency, rel=0.02)


def test_detects_fundamental_with_moderate_noise():
    signal = make_tone(220.0)
    noise = np.random.default_rng(42).normal(0.0, 0.025, signal.size)

    result = VocalPitchAnalyzer().analyze_frame(signal + noise)

    assert result.is_voiced
    assert result.frequency == pytest.approx(220.0, rel=0.02)


def test_silence_is_unvoiced():
    result = VocalPitchAnalyzer().analyze_frame(np.zeros(4096))

    assert not result.is_voiced
    assert result.frequency == 0.0
    assert result.note_name == "--"


def test_low_level_signal_is_unvoiced():
    result = VocalPitchAnalyzer().analyze_frame(make_tone(220.0, amplitude=0.0001))

    assert not result.is_voiced


def test_rejects_non_mono_frames():
    analyzer = VocalPitchAnalyzer()

    with pytest.raises(ValueError, match="one-dimensional mono"):
        analyzer.analyze_frame(np.zeros((4096, 2)))


def test_rejects_non_finite_audio_samples():
    signal = make_tone(220.0)
    signal[100] = np.nan

    with pytest.raises(ValueError, match="finite samples"):
        VocalPitchAnalyzer().analyze_frame(signal)


@pytest.mark.parametrize(
    "settings",
    [
        {"sample_rate": 0},
        {"min_frequency": 0.0},
        {"min_frequency": 500.0, "max_frequency": 200.0},
        {"max_frequency": 24000.0},
        {"confidence_threshold": 1.0},
        {"history_seconds": 0.0},
    ],
)
def test_rejects_invalid_analyzer_configuration(settings):
    with pytest.raises(ValueError):
        VocalPitchAnalyzer(**settings)


def test_reset_clears_temporal_measurements():
    analyzer = VocalPitchAnalyzer()
    for index in range(15):
        analyzer.analyze_frame(make_tone(220.0), timestamp=index * 0.05)

    analyzer.reset()
    result = analyzer.analyze_frame(make_tone(220.0), timestamp=1.0)

    assert result.is_voiced
    assert result.pitch_stability_cents == 0.0
    assert result.vibrato_rate_hz == 0.0
    assert result.vibrato_extent_cents == 0.0


def test_non_increasing_timestamps_reset_temporal_history():
    analyzer = VocalPitchAnalyzer()
    for index in range(15):
        analyzer.analyze_frame(make_tone(220.0), timestamp=index * 0.05)

    result = analyzer.analyze_frame(make_tone(220.0), timestamp=0.1)

    assert result.is_voiced
    assert result.pitch_stability_cents == 0.0
    assert result.vibrato_rate_hz == 0.0


def test_unvoiced_frame_breaks_stability_history():
    analyzer = VocalPitchAnalyzer()
    for index in range(15):
        analyzer.analyze_frame(make_tone(220.0), timestamp=index * 0.05)

    analyzer.analyze_frame(np.zeros(4096), timestamp=0.75)
    result = analyzer.analyze_frame(make_tone(220.0), timestamp=0.80)

    assert result.is_voiced
    assert result.pitch_stability_cents == 0.0
    assert result.vibrato_rate_hz == 0.0


def test_irregular_capture_intervals_produce_finite_stability_measurements():
    analyzer = VocalPitchAnalyzer()
    timestamp = 0.0
    results = []
    for index in range(30):
        results.append(analyzer.analyze_frame(make_tone(220.0), timestamp=timestamp))
        timestamp += 0.04 if index % 2 == 0 else 0.06

    assert results[-1].is_voiced
    assert np.isfinite(results[-1].pitch_stability_cents)
    assert np.isfinite(results[-1].vibrato_rate_hz)
    assert np.isfinite(results[-1].vibrato_extent_cents)
