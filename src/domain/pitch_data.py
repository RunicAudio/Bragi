# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Define shared pitch measurement data produced by audio analysis."""

from pydantic import BaseModel


class LivePitch(BaseModel):
    """Container model for real-time DSP pitch detection results."""

    frequency: float = 0.0
    note_name: str = "--"
    pitch_class: int = -1
    midi_number: int = -1
    cents_deviation: float = 0.0
    is_in_tune: bool = False
    is_silent: bool = True
    rms_level: float = 0.0
