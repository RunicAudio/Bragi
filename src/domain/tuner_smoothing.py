# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Smooth small pitch changes so the tuner display is easier to read."""

import math


class TunerPitchSmoother:
    """Smooth cents deviation without modifying raw pitch detection."""

    def __init__(self, time_constant: float = 0.18) -> None:
        if time_constant <= 0:
            raise ValueError("time_constant must be greater than zero")

        self.time_constant = time_constant
        self._filtered_cents: float | None = None
        self._last_timestamp: float | None = None
        self._active_midi_number: int | None = None

    def update(
        self,
        midi_number: int,
        cents: float,
        timestamp: float,
    ) -> float:
        """Return smoothed cents, resetting immediately on note changes."""

        if (
            self._filtered_cents is None
            or self._active_midi_number != midi_number
            or self._last_timestamp is None
        ):
            self._filtered_cents = cents
        else:
            elapsed = max(0.0, timestamp - self._last_timestamp)
            alpha = 1.0 - math.exp(-elapsed / self.time_constant)

            self._filtered_cents += alpha * (
                cents - self._filtered_cents
            )

        self._active_midi_number = midi_number
        self._last_timestamp = timestamp

        return self._filtered_cents

    def reset(self) -> None:
        """Clear smoothing state when the input becomes silent."""
        self._filtered_cents = None
        self._last_timestamp = None
        self._active_midi_number = None
