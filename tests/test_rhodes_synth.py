# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
import numpy as np
import pytest

from dsp.rhodes_synth import RhodesSynthesizer


@pytest.fixture
def synth():
    return RhodesSynthesizer(sample_rate=44100)


class TestRhodesRendering:
    def test_returns_mono_float32_buffer(self, synth):
        audio = synth.render_notes([60], 1.0)
        assert audio.dtype == np.float32
        assert audio.ndim == 1
        assert len(audio) == 44100

    def test_output_is_finite_and_bounded(self, synth):
        audio = synth.render_notes([60, 64, 67, 71], 1.5)
        assert np.all(np.isfinite(audio))
        assert np.max(np.abs(audio)) < 1.0

    @pytest.mark.parametrize("note", [21, 36, 48, 60, 72, 84, 96, 108])
    def test_full_piano_register_renders(self, synth, note):
        audio = synth.render_notes([note], 0.8)
        assert np.any(audio != 0)

    def test_fundamental_frequency_is_correct(self, synth):
        audio = synth.render_notes([69], 1.0)
        start, end = int(0.08 * synth.sample_rate), int(0.75 * synth.sample_rate)
        segment = audio[start:end]
        spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment))))
        frequencies = np.fft.rfftfreq(len(segment), 1 / synth.sample_rate)
        assert frequencies[np.argmax(spectrum)] == pytest.approx(440.0, abs=1.8)

    def test_higher_velocity_increases_level(self, synth):
        soft = synth.render_notes([60], 1.0, velocity=35)
        hard = synth.render_notes([60], 1.0, velocity=120)
        assert np.sqrt(np.mean(hard**2)) > np.sqrt(np.mean(soft**2))

    def test_higher_velocity_increases_attack_brightness(self, synth):
        def centroid(audio):
            segment = audio[: int(0.07 * synth.sample_rate)]
            windowed = segment * np.hanning(len(segment))
            spectrum = np.abs(np.fft.rfft(windowed))
            frequencies = np.fft.rfftfreq(len(segment), 1 / synth.sample_rate)
            return np.sum(frequencies * spectrum) / np.sum(spectrum)

        soft = synth.render_notes([60], 0.8, velocity=35)
        hard = synth.render_notes([60], 0.8, velocity=120)
        assert centroid(hard) > centroid(soft)

    def test_bass_pickup_growl_increases_with_velocity(self, synth):
        def centroid(audio):
            segment = audio[: int(0.07 * synth.sample_rate)]
            windowed = segment * np.hanning(len(segment))
            spectrum = np.abs(np.fft.rfft(windowed))
            frequencies = np.fft.rfftfreq(len(segment), 1 / synth.sample_rate)
            return np.sum(frequencies * spectrum) / np.sum(spectrum)

        soft = synth.render_notes([36], 0.8, velocity=35)
        hard = synth.render_notes([36], 0.8, velocity=120)
        assert centroid(hard) > centroid(soft)

    def test_hammer_overtones_decay_faster_than_fundamental(self, synth):
        audio = synth.render_notes([48], 0.8)
        early = audio[: int(0.06 * synth.sample_rate)]
        late = audio[int(0.20 * synth.sample_rate) : int(0.50 * synth.sample_rate)]

        def high_frequency_ratio(segment):
            spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment))))
            frequencies = np.fft.rfftfreq(len(segment), 1 / synth.sample_rate)
            total = np.sum(spectrum)
            return np.sum(spectrum[frequencies > 1800]) / total

        assert high_frequency_ratio(early) > high_frequency_ratio(late)

    def test_rendering_is_deterministic(self, synth):
        np.testing.assert_array_equal(
            synth.render_notes([60, 64, 67], 1.0),
            synth.render_notes([60, 64, 67], 1.0),
        )

    def test_buffer_starts_and_ends_at_zero(self, synth):
        audio = synth.render_notes([60], 1.0)
        assert audio[0] == pytest.approx(0.0, abs=1e-7)
        assert audio[-1] == pytest.approx(0.0, abs=1e-7)

    @pytest.mark.parametrize(
        "notes",
        [
            [48, 52, 55],
            [36, 43, 48, 52, 55, 60],
            [21, 28, 33, 37, 40, 45],
            [84, 88, 91, 95, 98, 102],
        ],
    )
    def test_chords_have_polyphonic_headroom(self, synth, notes):
        assert np.max(np.abs(synth.render_notes(notes, 1.2))) < 1.0

    def test_empty_note_list_returns_empty_buffer(self, synth):
        audio = synth.render_notes([], 1.0)
        assert audio.dtype == np.float32
        assert audio.size == 0

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"duration_sec": 0},
            {"duration_sec": -1},
            {"level": 0},
            {"level": 1.1},
            {"velocity": 0},
            {"velocity": 128},
        ],
    )
    def test_rejects_invalid_settings(self, synth, kwargs):
        settings = {"duration_sec": 1.0, "level": 0.7, "velocity": 96}
        settings.update(kwargs)
        with pytest.raises(ValueError):
            synth.render_notes([60], **settings)

    @pytest.mark.parametrize("note", [20, 109, 60.5, True, "60"])
    def test_rejects_invalid_midi_notes(self, synth, note):
        with pytest.raises(ValueError):
            synth.render_notes([note], 1.0)

    def test_rejects_invalid_sample_rate(self):
        with pytest.raises(ValueError):
            RhodesSynthesizer(0)
