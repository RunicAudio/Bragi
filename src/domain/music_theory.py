# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Convert between musical notes, MIDI numbers, pitch classes, and frequencies."""

import math

CHROMATIC_SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

CHROMATIC_FLATS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]

NATURAL_NOTE_PITCH_CLASSES = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}

PIANO_MIN_MIDI = 21  # A0
PIANO_MAX_MIDI = 108  # C8
PIANO_KEY_COUNT = 88


class MusicTheory:
    """Static utility methods for pitch classes and frequency conversion."""

    A4_FREQ = 440.0
    A4_MIDI = 69

    @staticmethod
    def note_to_pitch_class(note_name: str) -> int:
        """
        Convert a note name into a pitch class (0-11).

        Supports natural notes, sharps, flats, and enharmonic spellings.
        Returns -1 for invalid input.
        """

        if not isinstance(note_name, str):
            return -1

        clean_note = note_name.strip()

        if not clean_note:
            return -1

        # Normalize Unicode accidental symbols.
        clean_note = clean_note.replace("♯", "#").replace("♭", "b")

        letter = clean_note[0].upper()
        accidental = clean_note[1:]

        if letter not in NATURAL_NOTE_PITCH_CLASSES:
            return -1

        natural_pc = NATURAL_NOTE_PITCH_CLASSES[letter]

        if accidental == "":
            offset = 0
        elif accidental == "#":
            offset = 1
        elif accidental == "b":
            offset = -1
        else:
            return -1

        return (natural_pc + offset) % 12

    @staticmethod
    def frequency_to_midi_number(freq: float) -> int | None:
        """
        Convert a frequency into its nearest MIDI note number.

        The computed MIDI position is rounded to the nearest integer. At an
        exact x.5 semitone midpoint, Python's ties-to-even rule selects the
        even MIDI number: 69.5 rounds to 70, and 70.5 also rounds to 70.
        This avoids directional bias at exact midpoints. Returns None for
        invalid or non-positive frequencies.
        """
        if (
            isinstance(freq, bool)
            or not isinstance(freq, (int, float))
            or not math.isfinite(freq)
            or freq <= 0
        ):
            return None

        midi_num = 12 * math.log2(freq / MusicTheory.A4_FREQ) + MusicTheory.A4_MIDI

        return round(midi_num)

    @staticmethod
    def midi_number_to_frequency(midi_number: int) -> float:
        """
        Convert a MIDI note number into its equal-tempered frequency.

        Uses A4 = 440 Hz as the reference.
        """
        if not isinstance(midi_number, int) or isinstance(midi_number, bool):
            raise ValueError("MIDI number must be an integer.")

        return MusicTheory.A4_FREQ * (2 ** ((midi_number - MusicTheory.A4_MIDI) / 12))

    @staticmethod
    def midi_number_to_note_name(midi_number: int, prefer_flats: bool = False) -> str:
        """
        Convert a MIDI note number into a note name including its octave.

        Examples:
            48 -> C3
            60 -> C4
            69 -> A4
        """
        if not isinstance(midi_number, int) or isinstance(midi_number, bool):
            raise ValueError("MIDI number must be an integer.")

        pitch_class = midi_number % 12
        octave = (midi_number // 12) - 1

        note_name = MusicTheory.pitch_class_to_note(
            pitch_class, prefer_flats=prefer_flats
        )

        return f"{note_name}{octave}"

    @staticmethod
    def pitch_class_to_note(pitch_class: int, prefer_flats: bool = False) -> str:
        """
        Convert a pitch class into a note name.

        Sharp notation is the default for backward compatibility.
        Set prefer_flats=True to use flat spellings.
        """

        note_names = CHROMATIC_FLATS if prefer_flats else CHROMATIC_SHARPS

        return note_names[pitch_class % 12]

    @staticmethod
    def frequency_to_note_info(
        freq: float, prefer_flats: bool = False
    ) -> tuple[str, int, float]:
        """
        Convert frequency into note name, pitch class, and cents deviation.

        Sharp notation remains the default. The computed MIDI position is
        rounded to the nearest integer using Python's ties-to-even convention:
        at an exact x.5 midpoint, the even MIDI number wins. This matches
        frequency_to_midi_number().
        """

        if (
            isinstance(freq, bool)
            or not isinstance(freq, (int, float))
            or not math.isfinite(freq)
            or freq <= 0
        ):
            return ("--", -1, 0.0)

        midi_num = 12 * math.log2(freq / MusicTheory.A4_FREQ) + MusicTheory.A4_MIDI

        nearest_midi = round(midi_num)
        pitch_class = nearest_midi % 12

        note_name = MusicTheory.pitch_class_to_note(
            pitch_class, prefer_flats=prefer_flats
        )

        nearest_freq = MusicTheory.A4_FREQ * (
            2 ** ((nearest_midi - MusicTheory.A4_MIDI) / 12)
        )

        cents = 1200 * math.log2(freq / nearest_freq)

        return (note_name, pitch_class, cents)
