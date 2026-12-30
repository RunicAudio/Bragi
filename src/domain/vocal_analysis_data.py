# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Domain data contract for vocal pitch analysis results."""

from dataclasses import dataclass


@dataclass(frozen=True)
class VocalPitchAnalysis:
    """One vocal analysis frame and its recent temporal measurements."""

    frequency: float = 0.0
    midi_number: int = -1
    note_name: str = "--"
    cents_deviation: float = 0.0
    confidence: float = 0.0
    rms_level: float = 0.0
    is_voiced: bool = False
    pitch_stability_cents: float = 0.0
    vibrato_rate_hz: float = 0.0
    vibrato_extent_cents: float = 0.0
