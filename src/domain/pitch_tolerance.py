# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Decide whether a played note is close enough to the Trainer target."""

from core.app_state import LivePitch

TRAINER_PITCH_TOLERANCE_CENTS = 12.0


def is_trainer_note_acceptable(
    live_pitch: LivePitch,
    target_midi_number: int,
) -> bool:
    """Return whether a detected pitch matches a Trainer single-note target."""
    return (
        not live_pitch.is_silent
        and live_pitch.midi_number == target_midi_number
        and abs(live_pitch.cents_deviation)
        <= TRAINER_PITCH_TOLERANCE_CENTS
    )
