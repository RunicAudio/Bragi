# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for the interactive keyboard visualizer."""

import flet as ft

import pytest

from domain.keyboard_definitions import get_keyboard_configuration
from ui.components.keyboard_visualizer import KeyboardVisualizer


@pytest.mark.parametrize("key_count", [37, 61, 73, 88])
def test_visualizer_builds_one_control_for_each_key(key_count):
    visualizer = KeyboardVisualizer(
        get_keyboard_configuration(key_count),
        display_width=1000,
    )

    assert len(visualizer.keys) == key_count
    assert len(visualizer.key_controls) == key_count
    assert len(visualizer.key_positions) == key_count
    assert visualizer.content.width == pytest.approx(visualizer.keyboard_width)


def test_visualizer_places_black_keys_between_white_keys():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))
    keys_by_midi = {key.midi_number: key for key in visualizer.keys}

    c_sharp = keys_by_midi[37]
    d = keys_by_midi[38]

    assert c_sharp.is_black is True
    assert d.is_black is False
    assert visualizer.key_positions[37] < visualizer.key_positions[38]


def test_visualizer_scales_to_available_width():
    visualizer = KeyboardVisualizer(
        get_keyboard_configuration(88),
        display_width=900,
    )
    original_width = visualizer.keyboard_width
    original_height = visualizer.keyboard_height

    assert visualizer.resize_to_width(1100) is True
    assert visualizer.keyboard_width > original_width
    assert visualizer.keyboard_height > original_height
    assert visualizer.resize_to_width(1100) is False


def test_visualizer_keeps_a_minimum_key_width_when_space_is_limited():
    visualizer = KeyboardVisualizer(
        get_keyboard_configuration(88),
        display_width=300,
    )

    assert visualizer.white_key_width == visualizer.MIN_WHITE_KEY_WIDTH
    assert visualizer.keyboard_width > 300
    assert visualizer.keyboard_height < visualizer.KEYBOARD_HEIGHT


def test_visualizer_selection_updates_the_highlight():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))
    visualizer.set_selected_note(61)

    assert visualizer.selected_midi_number == 61
    assert visualizer.key_controls[61].bgcolor == ft.Colors.AMBER_400


def test_visualizer_notifies_view_when_a_key_is_selected():
    selected_notes = []
    visualizer = KeyboardVisualizer(
        get_keyboard_configuration(37),
        on_note_selected=selected_notes.append,
    )

    visualizer._select_note(64)

    assert selected_notes == [64]
    assert visualizer.selected_midi_number == 64
    assert visualizer.key_controls[64].bgcolor == ft.Colors.CYAN_100


def test_visualizer_can_clear_the_selected_key():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))
    visualizer.set_selected_note(None)

    assert visualizer.selected_midi_number is None
    assert visualizer.key_controls[60].bgcolor == ft.Colors.WHITE


def test_visualizer_rejects_notes_outside_the_selected_keyboard():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))

    with pytest.raises(ValueError, match="outside this keyboard"):
        visualizer.set_selected_note(20)


@pytest.mark.parametrize("width", [0, -1, True, "900"])
def test_visualizer_rejects_invalid_widths(width):
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))

    with pytest.raises(ValueError, match="positive number"):
        visualizer.resize_to_width(width)


def test_visualizer_can_change_keyboard_configuration():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))
    visualizer.set_configuration(get_keyboard_configuration(88))

    assert len(visualizer.keys) == 88
    assert len(visualizer.key_controls) == 88


def test_visualizer_highlights_root_and_other_pitch_classes():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))
    visualizer.set_highlighted_pitch_classes({0, 2, 4, 5, 7, 9, 11}, 0)

    assert visualizer.key_controls[60].bgcolor == ft.Colors.AMBER_200
    assert visualizer.key_controls[62].bgcolor == ft.Colors.LIGHT_BLUE_100
    assert visualizer.key_controls[61].bgcolor == "#252535"


def test_visualizer_rejects_invalid_highlight_pitch_classes():
    visualizer = KeyboardVisualizer(get_keyboard_configuration(37))

    with pytest.raises(ValueError, match="from 0 to 11"):
        visualizer.set_highlighted_pitch_classes({12}, 0)


def test_visualizer_keeps_leading_black_key_inside_custom_keyboard_bounds():
    from domain.keyboard_definitions import KeyboardConfiguration

    configuration = KeyboardConfiguration(
        key_count=12,
        lowest_midi_number=25,
        highest_midi_number=36,
        name="Custom C-sharp to C range",
    )
    visualizer = KeyboardVisualizer(configuration, display_width=600)

    first_key = visualizer.keys[0]
    first_white_key = next(key for key in visualizer.keys if not key.is_black)

    assert first_key.is_black is True
    assert visualizer.key_positions[first_key.midi_number] == pytest.approx(0.0)
    assert visualizer.key_positions[first_white_key.midi_number] == pytest.approx(
        visualizer.left_key_offset
    )
    assert visualizer.left_key_offset > 0
    assert visualizer.keyboard_width == pytest.approx(
        visualizer.white_key_count * visualizer.white_key_width
        + visualizer.left_key_offset
    )
