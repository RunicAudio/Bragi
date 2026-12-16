"""Procedural, dry Rhodes-style electric-piano synthesis for Ear Training."""
import numpy as np


class RhodesSynthesizer:
    """Render a restrained Rhodes-inspired sound without samples or effects."""

    _PARTIALS = np.array(
        [1.0, 0.43, 0.22, 0.12, 0.070, 0.040, 0.022, 0.012],
        dtype=np.float64,
    )

    def __init__(self, sample_rate: int = 44100) -> None:
        if not isinstance(sample_rate, int) or isinstance(sample_rate, bool) or sample_rate <= 0:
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
            if not isinstance(note, int) or isinstance(note, bool) or not 21 <= note <= 108:
                raise ValueError("MIDI notes must be integers from 21 to 108.")
        if not isinstance(duration_sec, (int, float)) or isinstance(duration_sec, bool) or not np.isfinite(duration_sec) or duration_sec <= 0:
            raise ValueError("Duration must be a finite positive number.")
        if not isinstance(level, (int, float)) or isinstance(level, bool) or not np.isfinite(level) or not 0 < level <= 1:
            raise ValueError("Playback level must be greater than 0 and at most 1.")
        if not isinstance(velocity, int) or isinstance(velocity, bool) or not 1 <= velocity <= 127:
            raise ValueError("Velocity must be an integer from 1 to 127.")

        count = int(self.sample_rate * duration_sec)
        if count <= 0:
            raise ValueError("Duration is too short for the selected sample rate.")

        t = np.arange(count, dtype=np.float64) / self.sample_rate
        mix = np.zeros(count, dtype=np.float64)
        velocity_position = velocity / 127.0
        velocity_gain = velocity_position ** 0.85
        # Fixed gain and sublinear polyphonic scaling replace phase-dependent
        # whole-buffer peak normalization and preserve useful chord headroom.
        note_gain = float(level) * 0.78 * velocity_gain / np.sqrt(len(notes))

        for midi in notes:
            f0 = 440.0 * (2.0 ** ((midi - 69) / 12.0))
            register = float(np.clip((midi - 36) / 60.0, 0.0, 1.0))
            brightness = 0.25 + 0.75 * velocity_position

            partials = self._PARTIALS.copy()
            for i in range(1, len(partials)):
                number = i + 1
                partials[i] *= (
                    1.0
                    + register * 0.75 * (number - 1) / 7.0
                    + brightness * 0.35 * (number - 1) / 7.0
                )
            partials /= np.sum(partials)

            inharmonicity = 0.00006 + register * 0.00004
            decay_base = 2.15 - 0.65 * register
            attack = 1.0 - np.exp(-t / 0.0035)
            voice = np.zeros(count, dtype=np.float64)

            for i, amplitude in enumerate(partials):
                number = i + 1
                frequency = number * f0 * np.sqrt(1.0 + inharmonicity * number**2)
                if frequency >= self.sample_rate * 0.5:
                    continue
                decay = decay_base / (1.0 + 0.45 * (number - 1))
                voice += (
                    amplitude
                    * np.sin(2.0 * np.pi * frequency * t)
                    * np.exp(-t / decay)
                )

            voice *= attack

            # Short, restrained tine/hammer transient; no noise or effects.
            transient_frequency = f0 * 2.4
            if transient_frequency < self.sample_rate * 0.5:
                voice += (
                    0.105
                    * brightness
                    * np.exp(-t / 0.022)
                    * np.sin(2.0 * np.pi * transient_frequency * t)
                )
            mix += voice * note_gain

        # Smoothly reach zero at the end of finite note buffers to avoid clicks.
        fade = min(count, max(1, int(self.sample_rate * 0.015)))
        mix[-fade:] *= np.linspace(1.0, 0.0, fade, endpoint=True)
        return mix.astype(np.float32)
