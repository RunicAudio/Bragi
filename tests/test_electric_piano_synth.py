import numpy as np
import pytest

from dsp.electric_piano_synth import ElectricPianoSynth


@pytest.fixture
def synth():
    return ElectricPianoSynth(sample_rate=48000)


def _rms(signal):
    return float(np.sqrt(np.mean(np.square(signal, dtype=np.float64))))


def test_midi_frequency_is_standard_a440(synth):
    assert synth.midi_frequency(69) == pytest.approx(440.0)


@pytest.mark.parametrize("note", [20, 109, 60.5, True])
def test_rejects_invalid_midi_notes(synth, note):
    with pytest.raises(ValueError):
        synth.render_note(note)


def test_renders_finite_stereo_float32(synth):
    audio = synth.render_note(60, duration_sec=0.8)
    assert audio.shape == (38400, 2)
    assert audio.dtype == np.float32
    assert np.isfinite(audio).all()
    assert np.max(np.abs(audio)) <= 0.96


def test_note_has_audible_attack_and_smooth_end(synth):
    audio = synth.render_note(60, duration_sec=1.0)
    assert _rms(audio[:2400]) > 0.001
    assert np.allclose(audio[-1], 0.0)


def test_higher_velocity_increases_level_and_brightness(synth):
    soft = synth.render_note(60, 1.0, velocity=32)
    hard = synth.render_note(60, 1.0, velocity=120)
    assert _rms(hard) > _rms(soft)
    # Compare early spectral centroid; harder strikes should be brighter.
    def centroid(x):
        spectrum = np.abs(np.fft.rfft(x[:8192, 0]))
        freqs = np.fft.rfftfreq(8192, 1 / synth.sample_rate)
        return float(np.sum(freqs * spectrum) / np.sum(spectrum))
    assert centroid(hard) > centroid(soft)


def test_chord_render_is_stereo_and_headroom_limited(synth):
    audio = synth.render_chord([60, 64, 67], duration_sec=1.0)
    assert audio.shape == (48000, 2)
    assert np.isfinite(audio).all()
    assert np.max(np.abs(audio)) <= 0.961


def test_empty_chord_is_empty_stereo_buffer(synth):
    assert synth.render_chord([]).shape == (0, 2)


def test_velocity_changes_timbre(synth):
    soft = synth.render_note(69, 0.5, velocity=24)
    hard = synth.render_note(69, 0.5, velocity=120)
    assert not np.allclose(soft, hard)
