# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for standard keyboard ranges and key mapping."""

import pytest

from domain.keyboard_definitions import (
    BLACK_KEY_PITCH_CLASSES,
    KeyboardConfiguration,
    get_keyboard_configuration,
    get_keyboard_keys,
)


@pytest.mark.parametrize(
    "key_count, lowest, highest, white_count",
    [
        (37, 36, 72, 22),
        (61, 36, 96, 36),
        (73, 28, 100, 43),
        (88, 21, 108, 52),
    ],
)
def test_standard_keyboard_ranges_and_white_key_counts(
    key_count,
    lowest,
    highest,
    white_count,
):
    configuration = get_keyboard_configuration(key_count)
    keys = get_keyboard_keys(configuration)

    assert configuration.key_count == key_count
    assert configuration.lowest_midi_number == lowest
    assert configuration.highest_midi_number == highest
    assert len(keys) == key_count
    assert sum(not key.is_black for key in keys) == white_count


@pytest.mark.parametrize("key_count", [37, 61, 73, 88])
def test_keyboard_keys_are_contiguous_midi_notes(key_count):
    configuration = get_keyboard_configuration(key_count)
    keys = get_keyboard_keys(configuration)

    assert [key.midi_number for key in keys] == list(
        range(
            configuration.lowest_midi_number,
            configuration.highest_midi_number + 1,
        )
    )


def test_black_keys_match_chromatic_pitch_classes():
    keys = get_keyboard_keys(get_keyboard_configuration(88))

    assert {
        key.midi_number % 12 for key in keys if key.is_black
    } == BLACK_KEY_PITCH_CLASSES


def test_white_key_indexes_advance_only_on_white_keys():
    keys = get_keyboard_keys(get_keyboard_configuration(37))
    white_indexes = [key.white_key_index for key in keys if not key.is_black]

    assert white_indexes == list(range(len(white_indexes)))
    for key in keys:
        if key.is_black:
            assert key.white_key_index >= 0


def test_keyboard_note_names_include_expected_octave_endpoints():
    assert get_keyboard_configuration(37).lowest_note_name == "C2"
    assert get_keyboard_configuration(37).highest_note_name == "C5"
    assert get_keyboard_configuration(73).lowest_note_name == "E1"
    assert get_keyboard_configuration(88).highest_note_name == "C8"


@pytest.mark.parametrize("key_count", [0, 25, 49, 76, 100])
def test_unsupported_keyboard_sizes_are_rejected(key_count):
    with pytest.raises(ValueError, match="Unsupported keyboard size"):
        get_keyboard_configuration(key_count)


@pytest.mark.parametrize("key_count", [True, 37.0, "61"])
def test_keyboard_size_requires_an_integer(key_count):
    with pytest.raises(TypeError):
        get_keyboard_configuration(key_count)


def test_keyboard_configuration_rejects_inconsistent_midi_range():
    with pytest.raises(ValueError, match="exactly key_count notes"):
        KeyboardConfiguration(
            key_count=37,
            lowest_midi_number=36,
            highest_midi_number=71,
            name="Invalid range",
        )


def test_keyboard_key_mapping_rejects_invalid_configuration():
    with pytest.raises(TypeError):
        get_keyboard_keys(None)
