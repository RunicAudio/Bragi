"""Lightweight, dry physical-model-inspired Rhodes synthesis for Ear Training.

The voice models the most audible parts of a Rhodes tine assembly:
a sustained tine mode, a quieter near-unison tonebar mode, and short-lived
inharmonic modes excited by the hammer. It intentionally omits pickup
saturation and external effects to keep harmonic recognition reliable.
"""

import numpy as np


class RhodesSynthesizer:
    """Render a restrained Rhodes-style electric-piano voice."""

    def __init__(self, sample_rate: int = 44100) -> None:
        if (
            not isinstance(sample_rate, int)
            or isinstance(sample_rate, bool)
            or sample_rate <= 0
        ):
            raise ValueError("Sample rate must be a positive integer.")
        self.sample_rate = sample_rate

    def render_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float,
        level: float = 0.70,
        velocity: int = 96,
    ) -> np.ndarray:
        """Render one note or a chord as a mono float32 buffer."""
        notes = list(midi_numbers)
        if not notes:
            return np.zeros(0, dtype=np.float32)

        for note in notes:
            if (
                not isinstance(note, int)
                or isinstance(note, bool)
                or not 21 <= note <= 108
            ):
                raise ValueError("MIDI notes must be integers from 21 to 108.")
        if (
            not isinstance(duration_sec, (int, float))
            or isinstance(duration_sec, bool)
            or not np.isfinite(duration_sec)
            or duration_sec <= 0
        ):
            raise ValueError("Duration must be a finite positive number.")
        if (
            not isinstance(level, (int, float))
            or isinstance(level, bool)
            or not np.isfinite(level)
            or not 0 < level <= 1
        ):
            raise ValueError("Playback level must be greater than 0 and at most 1.")
        if (
            not isinstance(velocity, int)
            or isinstance(velocity, bool)
            or not 1 <= velocity <= 127
        ):
            raise ValueError("Velocity must be an integer from 1 to 127.")

        count = int(self.sample_rate * duration_sec)
        if count <= 0:
            raise ValueError("Duration is too short for the selected sample rate.")

        t = np.arange(count, dtype=np.float64) / self.sample_rate
        mix = np.zeros(count, dtype=np.float64)

        velocity_position = velocity / 127.0
        brightness = 0.25 + 0.75 * velocity_position

        # Velocity changes both loudness and hammer-excited tine modes.
        # The fixed polyphonic coefficient leaves headroom without normalizing
        # each buffer, which would make question loudness depend on chord phase.
        velocity_gain = 0.42 + 0.58 * velocity_position**0.85
        note_gain = (
            float(level)
            * velocity_gain
            * 0.58
            / np.sqrt(len(notes))
        )

        for midi in notes:
            f0 = 440.0 * (2.0 ** ((midi - 69) / 12.0))
            register = float(np.clip((midi - 36) / 60.0, 0.0, 1.0))

            # A Rhodes tine is close to sinusoidal after its initial strike.
            # The quieter, slightly detuned tonebar mode adds gentle beating
            # rather than a stack of persistent synthetic harmonics.
            decay = (
                1.45
                + 0.72 * np.exp(-((midi - 65) / 22.0) ** 2)
                - 0.18 * register
            )
            attack = 1.0 - np.exp(-t / 0.0045)
            voice = (
                np.sin(2.0 * np.pi * f0 * t) * np.exp(-t / decay)
            )

            tonebar_detune_cents = 1.2 + 0.5 * register
            tonebar_frequency = f0 * (2.0 ** (tonebar_detune_cents / 1200.0))
            voice += (
                0.14
                * np.sin(2.0 * np.pi * tonebar_frequency * t + 0.35)
                * np.exp(-t / (decay * 0.68))
            )

            # Inharmonic tine modes provide the brief bell-like strike.
            # Their short decay is essential: they should not turn sustained
            # high-register chords into a harsh, distorted-sounding spectrum.
            hammer_modes = (
                (2.71, 0.15 * (1.0 - 0.42 * register), 0.040),
                (7.11, 0.045 * (1.0 - 0.50 * register), 0.020),
                (20.25, 0.008 * (1.0 - 0.65 * register), 0.008),
            )
            for ratio, amplitude, mode_decay in hammer_modes:
                frequency = ratio * f0
                if frequency >= self.sample_rate * 0.5:
                    continue
                velocity_amplitude = amplitude * (0.55 + 0.75 * brightness)
                # Harder strikes retain their bright hammer modes slightly longer.
                strike_decay = mode_decay * (0.85 + 0.30 * velocity_position)
                voice += (
                    velocity_amplitude
                    * np.sin(2.0 * np.pi * frequency * t + 0.2)
                    * np.exp(-t / strike_decay)
                )

            voice *= attack
            mix += voice * note_gain

        # Smoothly reach zero at the end of finite note buffers to avoid clicks.
        fade = min(count, max(1, int(self.sample_rate * 0.015)))
        mix[-fade:] *= np.linspace(1.0, 0.0, fade, endpoint=True)
        return mix.astype(np.float32)
