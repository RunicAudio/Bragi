"""
Lightweight additive Rhodes-style electric piano voice.

The model combines inharmonic tine partials, a velocity-sensitive hammer
transient, multi-stage amplitude decay and subtle stereo movement. It is
fully synthesized: no instrument recordings or external sample assets.
"""
from __future__ import annotations

import numpy as np


class ElectricPianoSynth:
    """Render stereo electric-piano notes from MIDI pitch and velocity."""

    def __init__(self, sample_rate: int = 48000) -> None:
        if not isinstance(sample_rate, int) or isinstance(sample_rate, bool) or sample_rate <= 0:
            raise ValueError("Sample rate must be a positive integer.")
        self.sample_rate = sample_rate

    @staticmethod
    def midi_frequency(midi_number: int) -> float:
        if not isinstance(midi_number, int) or isinstance(midi_number, bool) or not 21 <= midi_number <= 108:
            raise ValueError("MIDI note must be an integer from 21 to 108.")
        return 440.0 * (2.0 ** ((midi_number - 69) / 12.0))

    def render_note(
        self,
        midi_number: int,
        duration_sec: float = 1.0,
        velocity: int = 96,
        level: float = 0.70,
    ) -> np.ndarray:
        """Render one note as a float32 stereo buffer in [-1, 1]."""
        frequency = self.midi_frequency(midi_number)
        if not np.isfinite(duration_sec) or duration_sec <= 0:
            raise ValueError("Duration must be finite and positive.")
        if not isinstance(velocity, int) or isinstance(velocity, bool) or not 1 <= velocity <= 127:
            raise ValueError("Velocity must be an integer between 1 and 127.")
        if not np.isfinite(level) or not 0 < level <= 1:
            raise ValueError("Playback level must be greater than 0 and at most 1.")

        count = max(1, int(round(self.sample_rate * duration_sec)))
        t = np.arange(count, dtype=np.float64) / self.sample_rate
        v = velocity / 127.0
        brightness = v ** 0.72
        gain = (0.16 + 0.84 * v ** 1.35) * level

        # Slightly inharmonic tine partials. Their relative weights and
        # decay constants create the bell-like, woody Rhodes character.
        partial_numbers = np.arange(1.0, 9.0)
        inharmonicity = 0.00018 + 0.00012 * (midi_number / 108.0)
        partial_freqs = partial_numbers * frequency * np.sqrt(
            1.0 + inharmonicity * partial_numbers**2
        )
        partial_freqs = np.minimum(partial_freqs, self.sample_rate * 0.46)

        amplitudes = np.array([1.0, 0.48, 0.23, 0.12, 0.075, 0.045, 0.025, 0.014])
        amplitudes *= np.exp(-0.19 * (partial_numbers - 1.0) / max(0.35, brightness))
        amplitudes[1:] *= 0.55 + 0.65 * brightness

        # Upper partials decay faster than the fundamental.
        decay_times = np.array([2.8, 1.65, 1.05, 0.72, 0.50, 0.36, 0.27, 0.20])
        decay_times *= 0.82 + 0.38 * brightness
        partial_envelopes = np.exp(-t[:, None] / decay_times[None, :])
        phases = np.array([0.0, 0.17, -0.31, 0.42, -0.23, 0.61, -0.48, 0.29])
        oscillators = np.sin(
            2.0 * np.pi * t[:, None] * partial_freqs[None, :] + phases[None, :]
        )
        tone = np.sum(oscillators * partial_envelopes * amplitudes[None, :], axis=1)

        # Short, bright hammer/tine attack; velocity controls its level and
        # spectral emphasis. A few high partials make the onset articulate.
        transient_freqs = np.minimum(
            frequency * np.array([3.17, 5.43, 7.81]),
            self.sample_rate * 0.46,
        )
        transient = sum(
            weight * np.sin(2.0 * np.pi * f * t)
            for weight, f in zip((0.16, 0.09, 0.045), transient_freqs)
        )
        transient *= np.exp(-t / (0.012 + 0.018 * (1.0 - brightness)))
        attack = 1.0 - np.exp(-t / 0.0028)
        signal = (tone + transient * (0.35 + 0.85 * brightness)) * attack

        # Natural high-frequency damping plus a gentle overall decay.
        signal *= np.exp(-t / (4.8 + 1.2 * brightness))
        signal *= gain

        # Smooth ending ramp avoids a discontinuity when a fixed-duration
        # Ear Training note is truncated.
        fade_count = min(count, max(1, int(self.sample_rate * 0.012)))
        signal[-fade_count:] *= np.linspace(1.0, 0.0, fade_count)

        # Subtle decorrelated stereo image, not an exaggerated chorus.
        side = np.sin(2.0 * np.pi * (0.17 + frequency * 0.0007) * t + 0.7)
        width = 0.035 + 0.025 * brightness
        left = signal * (1.0 - width * side)
        right = signal * (1.0 + width * side)
        stereo = np.column_stack((left, right))

        peak = float(np.max(np.abs(stereo)))
        if peak > level:
            stereo *= level / peak
        return np.asarray(stereo, dtype=np.float32)

    def render_chord(
        self,
        midi_numbers: list[int],
        duration_sec: float = 1.0,
        velocity: int = 96,
        level: float = 0.70,
    ) -> np.ndarray:
        """Render a chord with shared headroom rather than normalizing voices."""
        if not midi_numbers:
            return np.zeros((0, 2), dtype=np.float32)
        voices = [
            self.render_note(note, duration_sec, velocity, level)
            for note in midi_numbers
        ]
        mixed = np.sum(voices, axis=0, dtype=np.float64)
        peak = float(np.max(np.abs(mixed)))
        if peak > level:
            mixed *= level / peak
        return mixed.astype(np.float32)
