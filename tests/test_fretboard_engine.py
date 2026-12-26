# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for instrument-aware fretboard note mapping."""

import pytest

from domain.fretboard_engine import FretboardEngine
from domain.instrument_definitions import (
    InstrumentType,
    TuningString,
    create_custom_configuration,
    get_standard_configuration,
)


def test_open_guitar_strings_map_to_their_open_midi_notes():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    positions = FretboardEngine(configuration).positions(end_fret=0)
    by_string = {position.string_number: position for position in positions}

    assert by_string[6].note_name == "E2"
    assert by_string[5].note_name == "A2"
    assert by_string[1].note_name == "E4"


def test_guitar_fret_increments_midi_by_one_semitone():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.GUITAR))
    position = next(
        p for p in engine.positions(start_fret=1, end_fret=1)
        if p.string_number == 6
    )
    assert position.fret == 1
    assert position.note_name == "F2"
    assert position.midi_number == 41


def test_banjo_short_string_begins_at_physical_fret_five():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.BANJO))
    positions = [
        p for p in engine.positions(start_fret=0, end_fret=7)
        if p.string_number == 5
    ]

    assert [(p.fret, p.note_name) for p in positions] == [
        (5, "G4"), (6, "G#4"), (7, "A4")
    ]


def test_banjo_short_string_is_excluded_before_its_start_fret():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.BANJO))
    positions = engine.positions(end_fret=4)
    assert all(position.string_number != 5 for position in positions)


def test_exact_midi_search_returns_multiple_locations():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.GUITAR))
    positions = engine.find_midi_positions(64)
    assert {(p.string_number, p.fret) for p in positions} >= {
        (1, 0), (2, 5), (3, 9), (4, 14), (5, 19)
    }


def test_pitch_class_search_finds_octave_equivalent_notes():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.GUITAR))
    positions = engine.find_pitch_class_positions(4)
    assert positions
    assert all(position.pitch_class == 4 for position in positions)
    assert {position.midi_number for position in positions} >= {40, 52, 64, 76}


def test_fret_range_is_inclusive_and_applies_to_physical_frets():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.GUITAR))
    positions = engine.positions(start_fret=3, end_fret=5)
    assert positions
    assert {position.fret for position in positions} == {3, 4, 5}


def test_custom_tuning_uses_configured_open_pitch():
    configuration = create_custom_configuration(
        InstrumentType.GUITAR,
        [
            TuningString(6, "D", 2),
            TuningString(5, "A", 2),
            TuningString(4, "D", 3),
            TuningString(3, "G", 3),
            TuningString(2, "A", 3),
            TuningString(1, "D", 4),
        ],
    )
    engine = FretboardEngine(configuration)
    open_low_string = engine.find_midi_positions(38)
    assert any(p.string_number == 6 and p.fret == 0 for p in open_low_string)


def test_invalid_configuration_and_fret_ranges_are_rejected():
    with pytest.raises(TypeError):
        FretboardEngine(None)
    engine = FretboardEngine(get_standard_configuration(InstrumentType.GUITAR))
    with pytest.raises(ValueError):
        engine.positions(start_fret=-1)
    with pytest.raises(ValueError):
        engine.positions(start_fret=5, end_fret=4)
    with pytest.raises(ValueError):
        engine.positions(end_fret=23)


def test_invalid_pitch_class_and_midi_inputs_are_rejected():
    engine = FretboardEngine(get_standard_configuration(InstrumentType.GUITAR))
    with pytest.raises(ValueError):
        engine.find_pitch_class_positions(12)
    with pytest.raises(ValueError):
        engine.find_midi_positions(128)
