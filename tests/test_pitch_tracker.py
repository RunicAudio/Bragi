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

from dsp.pitch_tracker import PitchTracker


@pytest.mark.parametrize(
    "frequency",
    [
        82.41,  # E2 - low E string
        110.00,  # A2
        146.83,  # D3
        196.00,  # G3
        246.94,  # B3
        329.63,  # E4 - high E string
        440.00,  # A4
        659.25,  # E5
    ],
)
def test_pitch_detection_accuracy(frequency):
    sample_rate = 48000
    duration = 4096 / sample_rate

    time = np.arange(4096) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


def test_silence_is_detected():
    tracker = PitchTracker(sample_rate=48000)
    signal = np.zeros(4096, dtype=np.float32)

    result = tracker.process_frame(signal)

    assert result.is_silent


def test_low_volume_signal_is_detected_as_silent():
    tracker = PitchTracker(sample_rate=48000)
    time = np.arange(4096) / 48000
    signal = 0.0001 * np.sin(2 * np.pi * 440 * time)

    result = tracker.process_frame(signal.astype(np.float32))

    assert result.is_silent


def test_sample_rate_can_be_changed():
    tracker = PitchTracker(sample_rate=44100)

    tracker.set_sample_rate(48000)

    assert tracker.sample_rate == 48000


def test_harmonic_rich_signal_detects_fundamental():
    sample_rate = 48000
    frequency = 110.0
    n = 4096

    time = np.arange(n) / sample_rate

    signal = (
        0.5 * np.sin(2 * np.pi * frequency * time)
        + 0.25 * np.sin(2 * np.pi * frequency * 2 * time)
        + 0.12 * np.sin(2 * np.pi * frequency * 3 * time)
        + 0.06 * np.sin(2 * np.pi * frequency * 4 * time)
    )

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


def test_noisy_harmonic_signal_detects_fundamental():
    sample_rate = 48000
    frequency = 110.0
    n = 4096

    time = np.arange(n) / sample_rate

    signal = (
        0.5 * np.sin(2 * np.pi * frequency * time)
        + 0.25 * np.sin(2 * np.pi * frequency * 2 * time)
        + 0.12 * np.sin(2 * np.pi * frequency * 3 * time)
        + 0.06 * np.sin(2 * np.pi * frequency * 4 * time)
    )

    rng = np.random.default_rng(42)
    noise = rng.normal(0, 0.03, n)

    noisy_signal = signal + noise

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(noisy_signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize(
    "amplitude",
    [
        0.05,
        0.10,
        0.25,
        0.50,
        0.90,
    ],
)
def test_pitch_detection_across_amplitudes(amplitude):
    sample_rate = 48000
    frequency = 220.0
    n = 4096

    time = np.arange(n) / sample_rate
    signal = amplitude * np.sin(2 * np.pi * frequency * time)

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


def test_tracks_consecutive_frequency_changes():
    sample_rate = 48000
    n = 4096

    frequencies = [
        110.0,
        220.0,
        329.63,
        146.83,
        110.0,
    ]

    tracker = PitchTracker(sample_rate=sample_rate)

    for frequency in frequencies:
        time = np.arange(n) / sample_rate
        signal = 0.5 * np.sin(2 * np.pi * frequency * time)

        result = tracker.process_frame(signal.astype(np.float32))

        assert not result.is_silent
        assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize(
    "frequency",
    [
        66.0,
        70.0,
        80.0,
        1000.0,
        1050.0,
        1108.73,  # C#6
        1318.51,  # E6, the highest standard guitar open-string octave note
        1318.51,  # E6, the standard 24-fret guitar ceiling
    ],
)
def test_pitch_detection_near_frequency_boundaries(frequency):
    sample_rate = 48000
    n = 4096

    time = np.arange(n) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize(
    "frequency",
    [
        82.41,  # Low E2
        110.00,  # A2
        146.83,  # D3
        196.00,  # G3
        246.94,  # B3
        329.63,  # High E4
    ],
)
def test_standard_guitar_open_strings(frequency):
    sample_rate = 48000
    n = 4096

    time = np.arange(n) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize(
    "frequency",
    [
        30.87,  # B0 - 5-string bass low B
        41.20,  # E1 - 4/5-string bass low E
        55.00,  # A1
        73.42,  # D2
        98.00,  # G2
    ],
)
def test_standard_bass_open_strings(frequency):
    sample_rate = 48000
    n = 4096

    time = np.arange(n) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    tracker = PitchTracker(
        sample_rate=sample_rate,
        min_freq=27.0,
    )

    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


def test_bass_detection_with_stronger_second_harmonic():
    sample_rate = 48000
    frequency = 41.20
    n = 4096

    time = np.arange(n) / sample_rate

    signal = (
        0.20 * np.sin(2 * np.pi * frequency * time)
        + 0.50 * np.sin(2 * np.pi * frequency * 2 * time)
        + 0.15 * np.sin(2 * np.pi * frequency * 3 * time)
    )

    tracker = PitchTracker(
        sample_rate=sample_rate,
        min_freq=27.0,
    )

    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


def test_bass_detection_with_dc_offset():
    sample_rate = 48000
    frequency = 41.20
    n = 4096

    time = np.arange(n) / sample_rate

    signal = 0.35 * np.sin(2 * np.pi * frequency * time) + 0.20

    tracker = PitchTracker(
        sample_rate=sample_rate,
        min_freq=27.0,
    )

    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


def test_low_bass_detection_with_noise():
    sample_rate = 48000
    frequency = 30.87
    n = 4096

    time = np.arange(n) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    rng = np.random.default_rng(42)
    noise = rng.normal(0, 0.03, n)

    noisy_signal = signal + noise

    tracker = PitchTracker(
        sample_rate=sample_rate,
        min_freq=27.0,
    )

    result = tracker.process_frame(noisy_signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize(
    "frequency",
    [
        30.87,  # B0
        41.20,  # E1
        55.00,  # A1
    ],
)
def test_bass_detection_with_stronger_third_harmonic(frequency):
    sample_rate = 48000
    n = 4096

    time = np.arange(n) / sample_rate

    signal = (
        0.15 * np.sin(2 * np.pi * frequency * time)
        + 0.25 * np.sin(2 * np.pi * frequency * 2 * time)
        + 0.50 * np.sin(2 * np.pi * frequency * 3 * time)
        + 0.10 * np.sin(2 * np.pi * frequency * 4 * time)
    )

    tracker = PitchTracker(
        sample_rate=sample_rate,
        min_freq=27.0,
    )

    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize(
    "frequency",
    [
        30.87,  # B0
        41.20,  # E1
        55.00,  # A1
    ],
)
def test_default_tracker_detects_low_bass_strings(frequency):
    sample_rate = 48000
    n = 4096

    time = np.arange(n) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    tracker = PitchTracker(sample_rate=sample_rate)
    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)



@pytest.mark.parametrize("sample_rate", [0, -1, 48000.0, True, "48000", float("inf")])
def test_rejects_invalid_sample_rate(sample_rate):
    with pytest.raises(ValueError):
        PitchTracker(sample_rate=sample_rate)


@pytest.mark.parametrize(
    "min_freq,max_freq",
    [
        (0, 1000),
        (-1, 1000),
        (100, 100),
        (200, 100),
        (float("nan"), 1000),
        (27, float("inf")),
        (True, 1000),
        ("27", 1000),
    ],
)
def test_rejects_invalid_frequency_limits(min_freq, max_freq):
    with pytest.raises(ValueError):
        PitchTracker(min_freq=min_freq, max_freq=max_freq)


@pytest.mark.parametrize("frequency", [100.0, 500.0])
def test_pitch_detection_includes_exact_configured_frequency_boundaries(frequency):
    sample_rate = 48000
    time = np.arange(4096) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)
    tracker = PitchTracker(sample_rate=sample_rate, min_freq=100.0, max_freq=500.0)

    result = tracker.process_frame(signal.astype(np.float32))

    assert not result.is_silent
    assert result.frequency == pytest.approx(frequency, rel=0.03)


@pytest.mark.parametrize("frequency", [90.0, 510.0])
def test_pitch_detection_rejects_frequencies_outside_configured_boundaries(frequency):
    sample_rate = 48000
    time = np.arange(4096) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)
    tracker = PitchTracker(sample_rate=sample_rate, min_freq=100.0, max_freq=500.0)

    result = tracker.process_frame(signal.astype(np.float32))

    assert result.is_silent


def test_rejects_frequency_limit_at_or_above_nyquist():
    with pytest.raises(ValueError, match="Nyquist"):
        PitchTracker(sample_rate=48000, max_freq=24000)


def test_sample_rate_update_rejects_max_frequency_at_nyquist():
    tracker = PitchTracker(sample_rate=48000, max_freq=1050)
    with pytest.raises(ValueError, match="Nyquist"):
        tracker.set_sample_rate(2100)


@pytest.mark.parametrize("frequency", [1396.91, 1500.0])  # F6 and above
def test_default_pitch_tracker_rejects_notes_above_e6(frequency):
    sample_rate = 48000
    time = np.arange(4096) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    result = PitchTracker(sample_rate=sample_rate).process_frame(
        signal.astype(np.float32)
    )

    assert result.is_silent


def test_pitch_tracker_detects_c_sharp_6():
    sample_rate = 48000
    frequency = 1108.73
    time = np.arange(4096) / sample_rate
    signal = 0.5 * np.sin(2 * np.pi * frequency * time)

    result = PitchTracker(sample_rate=sample_rate).process_frame(
        signal.astype(np.float32)
    )

    assert not result.is_silent
    assert result.note_name == "C#"
    assert result.midi_number == 85
    assert result.frequency == pytest.approx(frequency, rel=0.01)
