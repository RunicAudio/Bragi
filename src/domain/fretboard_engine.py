# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Calculate instrument fretboard note positions without UI dependencies."""

from dataclasses import dataclass

from domain.instrument_definitions import InstrumentConfiguration
from domain.music_theory import MusicTheory


@dataclass(frozen=True, slots=True)
class FretboardPosition:
    """A sounding note at one physical string and fret location."""

    string_number: int
    fret: int
    midi_number: int
    pitch_class: int
    note_name: str


class FretboardEngine:
    """Map MIDI notes and pitch classes onto a configured instrument."""

    def __init__(self, configuration: InstrumentConfiguration) -> None:
        if not isinstance(configuration, InstrumentConfiguration):
            raise TypeError("configuration must be an InstrumentConfiguration.")
        self.configuration = configuration

    def positions(
        self,
        start_fret: int = 0,
        end_fret: int | None = None,
        pitch_classes: set[int] | None = None,
    ) -> list[FretboardPosition]:
        """Return all matching positions in an inclusive physical fret range."""
        if (
            not isinstance(start_fret, int)
            or isinstance(start_fret, bool)
            or start_fret < 0
        ):
            raise ValueError("start_fret must be a non-negative integer.")

        if end_fret is None:
            end_fret = self.configuration.fret_count
        if (
            not isinstance(end_fret, int)
            or isinstance(end_fret, bool)
            or end_fret < start_fret
            or end_fret > self.configuration.fret_count
        ):
            raise ValueError(
                "end_fret must be an integer between start_fret "
                "and the instrument's configured fret count."
            )

        if pitch_classes is not None:
            if not isinstance(pitch_classes, (set, frozenset)):
                raise TypeError("pitch_classes must be a set of integers.")
            if any(
                not isinstance(pc, int)
                or isinstance(pc, bool)
                or not 0 <= pc <= 11
                for pc in pitch_classes
            ):
                raise ValueError("Pitch classes must be integers from 0 to 11.")

        found: list[FretboardPosition] = []
        for string in self.configuration.strings:
            first_fret = max(start_fret, string.start_fret)
            for fret in range(first_fret, end_fret + 1):
                midi_number = string.midi_number + (fret - string.start_fret)
                pitch_class = midi_number % 12
                if pitch_classes is not None and pitch_class not in pitch_classes:
                    continue
                found.append(
                    FretboardPosition(
                        string_number=string.string_number,
                        fret=fret,
                        midi_number=midi_number,
                        pitch_class=pitch_class,
                        note_name=MusicTheory.midi_number_to_note_name(midi_number),
                    )
                )
        return found

    def find_midi_positions(
        self,
        midi_number: int,
        start_fret: int = 0,
        end_fret: int | None = None,
    ) -> list[FretboardPosition]:
        """Find every physical location of one exact MIDI note."""
        self._validate_midi_number(midi_number)
        return [
            position
            for position in self.positions(start_fret, end_fret)
            if position.midi_number == midi_number
        ]

    def find_pitch_class_positions(
        self,
        pitch_class: int,
        start_fret: int = 0,
        end_fret: int | None = None,
    ) -> list[FretboardPosition]:
        """Find every location of a pitch class across all available octaves."""
        if (
            not isinstance(pitch_class, int)
            or isinstance(pitch_class, bool)
            or not 0 <= pitch_class <= 11
        ):
            raise ValueError("pitch_class must be an integer from 0 to 11.")
        return self.positions(
            start_fret,
            end_fret,
            pitch_classes={pitch_class},
        )

    def find_pitch_classes_positions(
        self,
        pitch_classes: set[int],
        start_fret: int = 0,
        end_fret: int | None = None,
    ) -> list[FretboardPosition]:
        """Find every location belonging to a supplied pitch-class collection."""
        return self.positions(
            start_fret,
            end_fret,
            pitch_classes=pitch_classes,
        )

    @staticmethod
    def _validate_midi_number(midi_number: int) -> None:
        if (
            not isinstance(midi_number, int)
            or isinstance(midi_number, bool)
            or not 0 <= midi_number <= 127
        ):
            raise ValueError("midi_number must be an integer from 0 to 127.")
