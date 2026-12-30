# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Define scale types and the notes that belong to each scale."""

from enum import Enum


class ScaleType(str, Enum):
    MAJOR = "Major"
    NATURAL_MINOR = "Natural Minor"
    MAJOR_PENTATONIC = "Major Pentatonic"
    MINOR_PENTATONIC = "Minor Pentatonic"


SCALE_FORMULAS: dict[ScaleType, list[int]] = {
    ScaleType.MAJOR: [0, 2, 4, 5, 7, 9, 11],
    ScaleType.NATURAL_MINOR: [0, 2, 3, 5, 7, 8, 10],
    ScaleType.MAJOR_PENTATONIC: [0, 2, 4, 7, 9],
    ScaleType.MINOR_PENTATONIC: [0, 3, 5, 7, 10],
}


class ScaleDefinition:
    """Represents a specific key and scale combination."""

    def __init__(self, root_note: str, scale_type: ScaleType):
        from domain.music_theory import MusicTheory

        if not isinstance(root_note, str):
            raise TypeError("root_note must be a string.")
        self.root_note = root_note.strip().upper()
        self.root_pitch_class = MusicTheory.note_to_pitch_class(self.root_note)
        if self.root_pitch_class < 0:
            raise ValueError(f"Invalid scale root note: {root_note!r}")

        try:
            self.scale_type = ScaleType(scale_type)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Unsupported scale type: {scale_type!r}") from exc

        offsets = SCALE_FORMULAS[self.scale_type]
        self.pitch_classes: set[int] = {
            (self.root_pitch_class + offset) % 12 for offset in offsets
        }
        self.ordered_pitch_classes: list[int] = [
            (self.root_pitch_class + offset) % 12 for offset in offsets
        ]

    def get_midi_sequence(self, root_midi: int) -> list[int]:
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
            root_midi + interval for interval in SCALE_FORMULAS[self.scale_type]
        ]
        sequence.append(root_midi + 12)
        return sequence
