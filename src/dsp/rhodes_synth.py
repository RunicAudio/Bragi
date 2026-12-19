# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Lightweight Rhodes-style synthesis with a nonlinear pickup response.

The model is intentionally procedural and dependency-light. It approximates the
tine motion with decaying modes, velocity-dependent hammer excitation, and a
smooth nonlinear magnetic-flux curve whose time derivative represents pickup
voltage. It is not a full finite-element model of a Rhodes pickup.
"""

import numpy as np


class RhodesSynthesizer:
    """Render a dry, restrained Rhodes-style electric-piano voice."""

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
        velocity_curve = velocity_position**0.85
        velocity_gain = 0.34 + 0.66 * velocity_curve

        # Fixed per-voice headroom: no buffer-dependent normalization.
        note_gain = float(level) * velocity_gain * 0.48 / np.sqrt(len(notes))

        for midi in notes:
            f0 = 440.0 * (2.0 ** ((midi - 69) / 12.0))
            register = float(np.clip((midi - 36) / 60.0, 0.0, 1.0))

            # The tine carries the sustained pitch. Its decay is longest in the
            # middle register and gently shorter toward the extremes.
            tine_decay = (
                1.55
                + 0.62 * np.exp(-((midi - 65) / 23.0) ** 2)
                - 0.16 * register
            )
            attack_time = 0.0022 + 0.0028 * (1.0 - velocity_curve)
            attack = 1.0 - np.exp(-t / attack_time)
            displacement = np.sin(2.0 * np.pi * f0 * t) * np.exp(-t / tine_decay)

            # The tonebar is mechanically coupled to the tine. We do not add
            # an artificial near-unison oscillator: that creates slow beating
            # which is not a faithful representation of the coupled assembly.
            # Its influence is approximated through tine decay and attack modes;
            # a full coupled-beam model remains outside this lightweight DSP.

            # Harder strikes shorten hammer contact and excite more inharmonic
            # tine modes. The modes decay quickly, leaving a near-sinusoidal body.
            strike_duration = 0.0060 - 0.0032 * velocity_curve
            hammer_modes = (
                (2.71, 0.055 + 0.105 * velocity_curve, 0.038),
                (7.11, 0.012 + 0.036 * velocity_curve, 0.017),
                (20.25, 0.002 + 0.008 * velocity_curve, 0.0065),
            )
            for ratio, amplitude, mode_decay in hammer_modes:
                frequency = ratio * f0
                if frequency >= self.sample_rate * 0.5:
                    continue
                mode_attack = 1.0 - np.exp(-t / max(strike_duration * 0.55, 1e-4))
                displacement += (
                    amplitude
                    * mode_attack
                    * np.sin(2.0 * np.pi * frequency * t + 0.18)
                    * np.exp(-t / mode_decay)
                )

            displacement *= attack

            # Approximate the magnetic pickup as a nonlinear flux curve.
            # The tine excursion is larger in the bass, where Rhodes pickups
            # exhibit more velocity-dependent growl. Pickup voltage is -dPsi/dt.
            excursion = (0.17 + 0.16 * (1.0 - register)) * (
                0.35 + 0.65 * velocity_curve
            )
            pickup_offset = 0.28
            pickup_position = pickup_offset + excursion * displacement
            flux = 1.0 / np.sqrt(1.0 + pickup_position**2)
            rest_slope = pickup_offset / (1.0 + pickup_offset**2) ** 1.5
            pickup_voltage = -np.gradient(flux, 1.0 / self.sample_rate)
            pickup_voltage[0] = 0.0
            voice = pickup_voltage / (
                rest_slope * excursion * (2.0 * np.pi * f0)
            )

            mix += voice * note_gain

        # Smoothly reach zero at the end of finite note buffers to avoid clicks.
        fade = min(count, max(1, int(self.sample_rate * 0.015)))
        mix[-fade:] *= np.linspace(1.0, 0.0, fade, endpoint=True)
        return mix.astype(np.float32)
