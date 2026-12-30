# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.

import pytest

from domain.music_theory import (
    PIANO_KEY_COUNT,
    PIANO_MAX_MIDI,
    PIANO_MIN_MIDI,
    MusicTheory,
)


class TestNoteToPitchClass:
    @pytest.mark.parametrize(
        "note, expected",
        [
            ("C", 0),
            ("C#", 1),
            ("D", 2),
            ("D#", 3),
            ("E", 4),
            ("F", 5),
            ("F#", 6),
            ("G", 7),
            ("G#", 8),
            ("A", 9),
            ("A#", 10),
            ("B", 11),
        ],
    )
    def test_all_chromatic_notes(self, note, expected):
        assert MusicTheory.note_to_pitch_class(note) == expected

    def test_note_names_are_case_insensitive(self):
        assert MusicTheory.note_to_pitch_class("c") == 0
        assert MusicTheory.note_to_pitch_class("f#") == 6

    def test_whitespace_is_ignored(self):
        assert MusicTheory.note_to_pitch_class(" C ") == 0

    @pytest.mark.parametrize("note", ["H", "X", "", "Invalid", "C##", "Dbb"])
    def test_invalid_notes_return_negative_one(self, note):
        assert MusicTheory.note_to_pitch_class(note) == -1


class TestPitchClassToNote:
    @pytest.mark.parametrize(
        "pitch_class, expected",
        [
            (0, "C"),
            (1, "C#"),
            (2, "D"),
            (3, "D#"),
            (4, "E"),
            (5, "F"),
            (6, "F#"),
            (7, "G"),
            (8, "G#"),
            (9, "A"),
            (10, "A#"),
            (11, "B"),
        ],
    )
    def test_all_pitch_classes(self, pitch_class, expected):
        assert MusicTheory.pitch_class_to_note(pitch_class) == expected

    def test_pitch_classes_wrap_above_twelve(self):
        assert MusicTheory.pitch_class_to_note(12) == "C"
        assert MusicTheory.pitch_class_to_note(13) == "C#"

    def test_negative_pitch_classes_wrap_below_zero(self):
        assert MusicTheory.pitch_class_to_note(-1) == "B"
        assert MusicTheory.pitch_class_to_note(-12) == "C"


class TestEnharmonicNoteSupport:
    @pytest.mark.parametrize(
        "note, expected",
        [
            ("Db", 1),
            ("Eb", 3),
            ("Gb", 6),
            ("Ab", 8),
            ("Bb", 10),
            ("C#", 1),
            ("D#", 3),
            ("F#", 6),
            ("G#", 8),
            ("A#", 10),
            ("E#", 5),
            ("Fb", 4),
            ("B#", 0),
            ("Cb", 11),
        ],
    )
    def test_enharmonic_notes(self, note, expected):
        assert MusicTheory.note_to_pitch_class(note) == expected

    def test_unicode_accidentals(self):
        assert MusicTheory.note_to_pitch_class("C♯") == 1
        assert MusicTheory.note_to_pitch_class("D♭") == 1

    def test_lowercase_flat_input(self):
        assert MusicTheory.note_to_pitch_class("db") == 1
        assert MusicTheory.note_to_pitch_class("bb") == 10


class TestFlatNotation:
    @pytest.mark.parametrize(
        "pitch_class, expected",
        [
            (0, "C"),
            (1, "Db"),
            (2, "D"),
            (3, "Eb"),
            (4, "E"),
            (5, "F"),
            (6, "Gb"),
            (7, "G"),
            (8, "Ab"),
            (9, "A"),
            (10, "Bb"),
            (11, "B"),
        ],
    )
    def test_flat_pitch_class_names(self, pitch_class, expected):
        assert (
            MusicTheory.pitch_class_to_note(pitch_class, prefer_flats=True) == expected
        )

    def test_default_output_remains_sharp_based(self):
        assert MusicTheory.pitch_class_to_note(1) == "C#"
        assert MusicTheory.pitch_class_to_note(10) == "A#"


class TestFrequencyToNoteInfo:
    @pytest.mark.parametrize(
        "frequency, expected_note, expected_pitch_class",
        [
            (440.00, "A", 9),
            (261.63, "C", 0),
            (329.63, "E", 4),
            (82.41, "E", 4),
            (110.00, "A", 9),
            (146.83, "D", 2),
            (196.00, "G", 7),
            (246.94, "B", 11),
        ],
    )
    def test_standard_frequencies(
        self,
        frequency,
        expected_note,
        expected_pitch_class,
    ):
        note, pitch_class, cents = MusicTheory.frequency_to_note_info(frequency)

        assert note == expected_note
        assert pitch_class == expected_pitch_class
        assert abs(cents) < 2.0

    def test_a4_is_exactly_zero_cents(self):
        note, pitch_class, cents = MusicTheory.frequency_to_note_info(440.0)

        assert note == "A"
        assert pitch_class == 9
        assert cents == pytest.approx(0.0, abs=0.001)

    @pytest.mark.parametrize("cents_offset", [-49, -25, -10, 10, 25, 49])
    def test_cents_deviation(self, cents_offset):
        frequency = 440.0 * (2 ** (cents_offset / 1200))

        note, pitch_class, cents = MusicTheory.frequency_to_note_info(frequency)

        assert note == "A"
        assert pitch_class == 9
        assert cents == pytest.approx(cents_offset, abs=0.001)

    @pytest.mark.parametrize(
        "frequency", [0, -100, float("nan"), float("inf"), -float("inf"), True, "440"]
    )
    def test_invalid_frequencies_return_sentinel(self, frequency):
        assert MusicTheory.frequency_to_note_info(frequency) == ("--", -1, 0.0)
        assert MusicTheory.frequency_to_midi_number(frequency) is None


def test_frequency_conversion_supports_flat_notation():
    note, pitch_class, cents = MusicTheory.frequency_to_note_info(
        277.18, prefer_flats=True
    )

    assert note == "Db"
    assert pitch_class == 1
    assert abs(cents) < 2.0


class TestPianoMidiFoundation:
    def test_piano_range_constants(self):
        assert PIANO_MIN_MIDI == 21
        assert PIANO_MAX_MIDI == 108
        assert PIANO_MAX_MIDI - PIANO_MIN_MIDI + 1 == PIANO_KEY_COUNT

    def test_piano_range_boundary_note_names(self):
        assert MusicTheory.midi_number_to_note_name(PIANO_MIN_MIDI) == "A0"
        assert MusicTheory.midi_number_to_note_name(PIANO_MAX_MIDI) == "C8"

    @pytest.mark.parametrize(
        "midi_number, expected_frequency",
        [
            (21, 27.5),
            (69, 440.0),
            (108, 4186.009),
        ],
    )
    def test_midi_to_frequency(self, midi_number, expected_frequency):
        assert MusicTheory.midi_number_to_frequency(midi_number) == pytest.approx(
            expected_frequency, rel=0.00001
        )

    def test_midi_frequency_round_trip(self):
        for midi_number in range(PIANO_MIN_MIDI, PIANO_MAX_MIDI + 1):
            frequency = MusicTheory.midi_number_to_frequency(midi_number)

            assert MusicTheory.frequency_to_midi_number(frequency) == midi_number

    @pytest.mark.parametrize("invalid", [True, False, 60.5, "60", None])
    def test_midi_to_frequency_rejects_invalid_input(self, invalid):
        with pytest.raises(ValueError):
            MusicTheory.midi_number_to_frequency(invalid)


@pytest.mark.parametrize(
    "midi_position,expected_midi",
    [
        (69.5, 70),  # Halfway between A4 (69) and A#4 (70): even upper note.
        (70.5, 70),  # Halfway between A#4 (70) and B4 (71): even lower note.
    ],
)
def test_frequency_to_midi_uses_ties_to_even_at_semitone_midpoints(
    midi_position, expected_midi
):
    frequency = 440.0 * (2 ** ((midi_position - 69) / 12))

    assert MusicTheory.frequency_to_midi_number(frequency) == expected_midi


@pytest.mark.parametrize(
    "midi_position,expected_note",
    [
        (69.5, "A#"),
        (70.5, "A#"),
    ],
)
def test_frequency_to_note_info_uses_ties_to_even_at_semitone_midpoints(
    midi_position, expected_note
):
    frequency = 440.0 * (2 ** ((midi_position - 69) / 12))

    note_name, _, _ = MusicTheory.frequency_to_note_info(frequency)

    assert note_name == expected_note
