# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for the SVG fretboard renderer and live note markers."""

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


def test_neck_svg_renders_wood_frets_strings_and_position_markers(
    visualizer: FretboardVisualizer,
):
    svg = visualizer._neck_image.src

    assert isinstance(svg, str)
    assert "<linearGradient id=\"wood\"" in svg
    assert "<linearGradient id=\"wire\"" in svg
    assert "<linearGradient id=\"string\"" in svg
    assert 'stroke="#eee6d1"' in svg
    assert 'r="7.5"' in svg
    assert svg.count('stroke="url(#string)"') == 6


def test_target_note_is_rendered_at_every_matching_position(
    visualizer: FretboardVisualizer,
):
    visualizer.set_highlights(target_midi_number=64)

    svg = visualizer._marker_image.src
    assert "#ffb300" in svg
    assert svg.count(">E4</text>") >= 2


def test_live_note_marker_reflects_correct_and_incorrect_answers(
    visualizer: FretboardVisualizer,
):
    visualizer.set_highlights(
        target_midi_number=64,
        live_midi_number=64,
        live_is_acceptable=True,
    )
    assert "#22c55e" in visualizer._marker_image.src

    visualizer.set_highlights(
        target_midi_number=64,
        live_midi_number=65,
        live_is_acceptable=False,
    )
    assert "#ef4444" in visualizer._marker_image.src
    assert "#ffb300" in visualizer._marker_image.src


def test_pitch_class_markers_cover_all_octaves_and_can_be_cleared(
    visualizer: FretboardVisualizer,
):
    visualizer.set_highlights(pitch_classes={4})
    svg = visualizer._marker_image.src

    assert "#06b6d4" in svg
    assert svg.count(">E") >= 2

    visualizer.set_highlights()
    assert "#06b6d4" not in visualizer._marker_image.src


def test_fret_positions_follow_equal_tempered_physical_spacing(
    visualizer: FretboardVisualizer,
):
    x0 = visualizer._fret_x(0)
    x1 = visualizer._fret_x(1)
    x2 = visualizer._fret_x(2)
    x12 = visualizer._fret_x(12)

    assert x0 < x1 < x2 < x12
    assert x1 - x0 > x2 - x1
    expected_twelfth_fret = visualizer.LEFT + (
        (visualizer.NECK_END - visualizer.LEFT)
        * 0.5
        / (1.0 - 2.0 ** (-(visualizer.end_fret + 1) / 12.0))
    )
    assert x12 == pytest.approx(expected_twelfth_fret)


def test_short_string_markers_begin_at_the_configured_physical_fret():
    configuration = get_standard_configuration(InstrumentType.BANJO)
    visualizer = FretboardVisualizer(configuration)

    fifth_string_positions = [
        position
        for position in visualizer._positions
        if position.string_number == 5
    ]
    assert fifth_string_positions
    assert min(position.fret for position in fifth_string_positions) == 5

    marker_svg = visualizer._marker_image.src
    assert 'cx="29.00"' not in marker_svg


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


def test_fretboard_images_are_layered_and_centered(visualizer):
    assert isinstance(visualizer.content, ft.Stack)
    assert visualizer.content.controls == [
        visualizer._neck_image,
        visualizer._marker_image,
    ]
    assert visualizer.alignment == ft.Alignment.CENTER
