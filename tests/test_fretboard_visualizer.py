# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for live and target highlighting in the fretboard visualizer."""

import flet as ft
import pytest

from domain.instrument_definitions import (
    InstrumentType,
    get_standard_configuration,
)
from ui.components.fretboard_visualizer import FretboardVisualizer


@pytest.fixture
def visualizer() -> FretboardVisualizer:
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    return FretboardVisualizer(configuration)


def test_target_note_is_highlighted_at_every_matching_position(
    visualizer: FretboardVisualizer,
):
    visualizer.set_highlights(target_midi_number=64)

    assert visualizer._position_cells[(1, 0)].bgcolor == ft.Colors.AMBER_600
    assert visualizer._position_cells[(2, 5)].bgcolor == ft.Colors.AMBER_600


def test_live_note_highlight_reflects_correct_and_incorrect_answers(
    visualizer: FretboardVisualizer,
):
    visualizer.set_highlights(
        target_midi_number=64,
        live_midi_number=64,
        live_is_acceptable=True,
    )
    assert visualizer._position_cells[(1, 0)].bgcolor == ft.Colors.GREEN_700

    visualizer.set_highlights(
        target_midi_number=64,
        live_midi_number=65,
        live_is_acceptable=False,
    )
    assert visualizer._position_cells[(1, 0)].bgcolor == ft.Colors.AMBER_600
    assert visualizer._position_cells[(1, 1)].bgcolor == ft.Colors.RED_700


def test_pitch_class_highlights_cover_all_octaves_and_can_be_cleared(
    visualizer: FretboardVisualizer,
):
    visualizer.set_highlights(pitch_classes={4})

    assert visualizer._position_cells[(1, 0)].bgcolor == ft.Colors.CYAN_800
    assert visualizer._position_cells[(2, 5)].bgcolor == ft.Colors.CYAN_800

    visualizer.set_highlights()
    assert visualizer._position_cells[(1, 0)].bgcolor != ft.Colors.CYAN_800


@pytest.mark.parametrize(
    "kwargs",
    [
        {"pitch_classes": {12}},
        {"target_midi_number": -1},
        {"live_midi_number": 128},
        {"live_is_acceptable": "yes"},
        {"live_is_acceptable": 1},
    ],
)
def test_invalid_highlight_values_are_rejected(kwargs):
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    with pytest.raises(ValueError):
        FretboardVisualizer(configuration, **kwargs)
