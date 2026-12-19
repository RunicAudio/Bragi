# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/domain/scale_definitions.py
===============================
Scale formulas and pitch-class/MIDI scale definitions.
"""

from enum import Enum
from typing import Dict, List, Set


class ScaleType(str, Enum):
    MAJOR = "Major"
    NATURAL_MINOR = "Natural Minor"
    MAJOR_PENTATONIC = "Major Pentatonic"
    MINOR_PENTATONIC = "Minor Pentatonic"


SCALE_FORMULAS: Dict[ScaleType, List[int]] = {
    ScaleType.MAJOR: [0, 2, 4, 5, 7, 9, 11],
    ScaleType.NATURAL_MINOR: [0, 2, 3, 5, 7, 8, 10],
    ScaleType.MAJOR_PENTATONIC: [0, 2, 4, 7, 9],
    ScaleType.MINOR_PENTATONIC: [0, 3, 5, 7, 10],
}


class ScaleDefinition:
    """Represents a specific key and scale combination."""

    def __init__(self, root_note: str, scale_type: ScaleType):
        from domain.music_theory import MusicTheory
        self.root_note = root_note.strip().upper()
        self.scale_type = scale_type
        self.root_pitch_class = MusicTheory.note_to_pitch_class(self.root_note)

        offsets = SCALE_FORMULAS.get(scale_type, [0, 2, 4, 5, 7, 9, 11])
        self.pitch_classes: Set[int] = {(self.root_pitch_class + offset) % 12 for offset in offsets}
        self.ordered_pitch_classes: List[int] = [(self.root_pitch_class + offset) % 12 for offset in offsets]

    def get_midi_sequence(self, root_midi: int) -> List[int]:
        """Return the scale from its root through the octave above."""
        if (
            isinstance(root_midi, bool)
            or not isinstance(root_midi, int)
            or not 0 <= root_midi <= 115
        ):
            raise ValueError("Root MIDI note must be an integer from 0 to 115.")

        if root_midi % 12 != self.root_pitch_class:
            raise ValueError("Root MIDI note does not match this scale's root.")

        sequence = [
            root_midi + interval
            for interval in SCALE_FORMULAS[self.scale_type]
        ]
        sequence.append(root_midi + 12)
        return sequence
