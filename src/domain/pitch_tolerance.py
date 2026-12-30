# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Apply the Trainer note-matching tolerance.

The Trainer accepts pitches within ±12 cents of the target. This recognition
threshold allows small live-performance and pitch-estimation variation while
still requiring the detected MIDI note to match. It is intentionally distinct
from PitchTracker’s stricter ±10-cent in-tune indicator, which reports general
tuning precision rather than whether a Trainer exercise target has matched.
"""

from domain.pitch_data import LivePitch

TRAINER_PITCH_TOLERANCE_CENTS = 12.0


def is_trainer_note_acceptable(
    live_pitch: LivePitch,
    target_midi_number: int,
) -> bool:
    """Return whether a detected pitch matches a Trainer single-note target.

    The ±12-cent boundary is inclusive and separate from PitchTracker’s
    ±10-cent tuning-status indicator.
    """
    return (
        not live_pitch.is_silent
        and live_pitch.midi_number == target_midi_number
        and abs(live_pitch.cents_deviation) <= TRAINER_PITCH_TOLERANCE_CENTS
    )
