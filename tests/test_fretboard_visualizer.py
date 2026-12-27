# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for the SVG fretboard renderer and live note markers."""

from dataclasses import replace
import xml.etree.ElementTree as ET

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


def test_neck_svg_renders_wood_frets_strings_and_rune_inlays(
    visualizer: FretboardVisualizer,
):
    svg = visualizer._neck_svg

    assert isinstance(svg, str)
    assert isinstance(visualizer._neck_image.src, bytes)
    assert visualizer._neck_image.src.startswith(bytes.fromhex("89504E470D0A1A0A"))
    assert '<linearGradient id="wood"' in svg
    assert '<linearGradient id="wire"' in svg
    assert '<linearGradient id="string"' in svg
    assert 'fill="#eee6d1"' in svg
    assert 'data-role="bragi-inlay"' in svg
    assert 'data-glyph="ᛒ"' in svg
    assert 'r="7.5"' not in svg
    assert svg.count('data-role="fretboard-string"') == len(visualizer._strings)


def test_bragi_runes_are_followed_by_conventional_fretboard_dots(visualizer):
    root = ET.fromstring(visualizer._neck_svg)
    namespace = {"svg": "http://www.w3.org/2000/svg"}
    runes = root.findall(".//svg:g[@data-role='bragi-inlay']", namespace)
    dots = root.findall(".//svg:circle[@data-role='standard-inlay']", namespace)

    assert [
        (int(inlay.attrib["data-fret"]), inlay.attrib["data-letter"]) for inlay in runes
    ] == [(1, "B"), (3, "R"), (5, "A"), (7, "G"), (9, "I")]

    assert [int(dot.attrib["data-fret"]) for dot in dots] == [12, 12, 15, 17, 19, 21]
    assert all(dot.attrib["r"] == "5.2" for dot in dots)


def test_24_fret_configuration_includes_the_fret_24_inlay():
    configuration = replace(
        get_standard_configuration(InstrumentType.GUITAR),
        fret_count=24,
    )
    visualizer = FretboardVisualizer(configuration)
    root = ET.fromstring(visualizer._neck_svg)
    namespace = {"svg": "http://www.w3.org/2000/svg"}
    dots = root.findall(".//svg:circle[@data-role='standard-inlay']", namespace)

    assert [int(dot.attrib["data-fret"]) for dot in dots] == [
        12,
        12,
        15,
        17,
        19,
        21,
        24,
    ]


def test_rune_inlays_are_decorative_and_do_not_depend_on_note_highlights(visualizer):
    original_neck = visualizer._neck_svg
    visualizer.set_highlights(pitch_classes={0, 2, 4, 7, 9}, target_midi_number=64)

    assert visualizer._neck_svg == original_neck
    assert 'data-role="bragi-inlay"' in visualizer._neck_svg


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
    nut_exit = visualizer.NUT_X + visualizer.NUT_WIDTH
    expected_twelfth_fret = nut_exit + (
        (visualizer.NECK_END - nut_exit)
        * 0.5
        / (1.0 - 2.0 ** (-(visualizer.end_fret + 1) / 12.0))
    )
    assert x12 == pytest.approx(expected_twelfth_fret)


def test_short_string_markers_begin_at_the_configured_physical_fret():
    configuration = get_standard_configuration(InstrumentType.BANJO)
    visualizer = FretboardVisualizer(configuration)

    fifth_string_positions = [
        position for position in visualizer._positions if position.string_number == 5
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


def test_fretboard_images_are_layered_inside_zoomable_viewer_and_centered(
    visualizer,
):
    assert isinstance(visualizer.content, ft.InteractiveViewer)
    assert visualizer.content.content is visualizer._fretboard_stack
    assert isinstance(visualizer._fretboard_stack, ft.Stack)
    assert visualizer._fretboard_stack.controls == [
        visualizer._neck_image,
        visualizer._marker_image,
    ]
    assert visualizer.alignment == ft.Alignment.CENTER


def test_fretboard_viewer_supports_zoom_and_pan(visualizer):
    viewer = visualizer.content

    assert viewer.pan_enabled is True
    assert viewer.scale_enabled is True
    assert viewer.trackpad_scroll_causes_scale is True
    assert viewer.constrained is False
    assert viewer.min_scale == 1.0
    assert viewer.max_scale == 3.0
    assert viewer.content is visualizer._fretboard_stack


@pytest.mark.parametrize(
    "instrument_type, expected_string_count",
    [
        (InstrumentType.GUITAR, 6),
        (InstrumentType.BASS, 4),
        (InstrumentType.UKULELE, 4),
        (InstrumentType.BARITONE_UKULELE, 4),
        (InstrumentType.BANJO, 5),
    ],
)
def test_visualizer_adapts_string_geometry_and_labels_to_instrument(
    instrument_type: InstrumentType,
    expected_string_count: int,
):
    configuration = get_standard_configuration(instrument_type)
    visualizer = FretboardVisualizer(configuration)
    svg = visualizer._neck_svg

    assert svg.count('data-role="fretboard-string"') == expected_string_count
    for string in configuration.strings:
        assert f"{string.string_number}  {string.note_name}" in svg
    assert configuration.tuning_name.upper() in svg

    y_positions = [
        visualizer._string_y(index) for index in range(expected_string_count)
    ]
    assert y_positions == sorted(y_positions)
    assert len(set(y_positions)) == expected_string_count


def test_four_string_instrument_uses_available_neck_height():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.BASS))

    first_y = visualizer._string_y(0)
    last_y = visualizer._string_y(3)

    lane_height = (visualizer.HEIGHT - visualizer.TOP - visualizer.BOTTOM) / 4
    assert first_y == pytest.approx(visualizer.TOP + lane_height / 2)
    assert last_y == pytest.approx(
        visualizer.HEIGHT - visualizer.BOTTOM - lane_height / 2
    )
    assert last_y - first_y > 150
    assert first_y - visualizer.TOP == pytest.approx(
        visualizer.HEIGHT - visualizer.BOTTOM - last_y
    )


def test_custom_tuning_is_reflected_in_visual_string_labels():
    from domain.instrument_definitions import (
        TuningString,
        create_custom_configuration,
    )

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
    visualizer = FretboardVisualizer(configuration)
    svg = visualizer._neck_svg

    assert "CUSTOM" in svg
    assert "6  D2" in svg
    assert "2  A3" in svg
    assert "1  D4" in svg


def test_open_string_markers_are_on_headstock_side_of_nut():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.GUITAR))
    open_position = next(
        position for position in visualizer._positions if position.fret == 0
    )
    visualizer.set_highlights(target_midi_number=open_position.midi_number)
    svg = visualizer._build_marker_svg()
    radius = 13
    expected_x = visualizer.NUT_X - radius

    assert f'cx="{expected_x:.2f}"' in svg
    assert expected_x < visualizer.NUT_X
    assert expected_x + radius == pytest.approx(visualizer.NUT_X)


def test_fret_labels_are_centered_inside_their_numbered_fret_spaces():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.GUITAR))
    svg = visualizer._build_neck_svg()

    for fret in (1, 2, 3, 5, 7, 9, 12):
        expected_x = visualizer._fret_center_x(fret)
        assert f'<text x="{expected_x:.2f}" y="12"' in svg


def test_nut_is_a_distinct_component_before_the_first_fret_wire():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.GUITAR))
    svg = visualizer._build_neck_svg()
    nut_exit = visualizer.NUT_X + visualizer.NUT_WIDTH
    first_fret_x = visualizer._fret_x(1)

    assert (
        f'<rect x="{visualizer.NUT_X}" y="12" '
        f'width="{visualizer.NUT_WIDTH}" '
        f'height="{visualizer.HEIGHT - 24}"'
    ) in svg
    assert first_fret_x > nut_exit
    assert visualizer._fret_center_x(0) == pytest.approx((nut_exit + first_fret_x) / 2)


@pytest.mark.parametrize(
    "instrument_type",
    [
        InstrumentType.GUITAR,
        InstrumentType.BASS,
        InstrumentType.UKULELE,
        InstrumentType.BARITONE_UKULELE,
        InstrumentType.BANJO,
    ],
)
def test_string_edge_margins_are_half_the_string_lane_spacing(instrument_type):
    visualizer = FretboardVisualizer(get_standard_configuration(instrument_type))
    count = len(visualizer._strings)
    lane_height = (visualizer.HEIGHT - visualizer.TOP - visualizer.BOTTOM) / count

    top_margin = visualizer._string_y(0) - visualizer.TOP
    bottom_margin = (
        visualizer.HEIGHT - visualizer.BOTTOM - visualizer._string_y(count - 1)
    )

    assert top_margin == pytest.approx(lane_height / 2)
    assert bottom_margin == pytest.approx(lane_height / 2)


def test_headstock_curves_into_a_distinct_nut_before_the_first_fret():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.GUITAR))
    svg = visualizer._build_neck_svg()
    nut_exit = visualizer.NUT_X + visualizer.NUT_WIDTH

    assert '<path d="M ' in svg
    assert f'x="{visualizer.NUT_X}" y="12"' in svg
    assert visualizer.NUT_X > visualizer.LEFT
    assert visualizer._fret_x(0) == pytest.approx(nut_exit)
    assert visualizer._fret_x(1) > nut_exit
    assert visualizer._fret_center_x(0) > visualizer.NUT_X


def test_compact_visualizer_preserves_neck_aspect_ratio():
    visualizer = FretboardVisualizer(
        get_standard_configuration(InstrumentType.GUITAR),
        target_midi_number=64,
        end_fret=12,
        display_width=600,
    )

    assert visualizer.width == 600
    assert visualizer.height == round(252 * 600 / 1180)
    assert visualizer._neck_image.fit == ft.BoxFit.CONTAIN
    assert visualizer.content is visualizer._fretboard_viewer
    assert visualizer._fretboard_stack.width == 600
    assert visualizer._fretboard_stack.height == visualizer.height


@pytest.mark.parametrize("display_width", [0, -1, True, 1.5])
def test_invalid_display_width_is_rejected(display_width):
    with pytest.raises(ValueError):
        FretboardVisualizer(
            get_standard_configuration(InstrumentType.GUITAR),
            display_width=display_width,
        )


def test_banjo_headstock_only_shows_tuners_for_full_length_strings():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.BANJO))
    svg = visualizer._build_neck_svg()

    assert len(visualizer._headstock_strings) == 4
    assert svg.count('r="4.2"') == 4


def test_neck_svg_is_well_formed_and_uses_renderer_compatible_features(
    visualizer: FretboardVisualizer,
):
    svg = visualizer._neck_svg
    root = ET.fromstring(svg)

    assert root.tag.endswith("svg")
    assert "<filter" not in svg
    assert "filter=" not in svg
    assert "<linearGradient" in svg


def test_numbered_fret_centers_are_between_their_correct_fret_wires():
    visualizer = FretboardVisualizer(get_standard_configuration(InstrumentType.GUITAR))

    for fret in range(1, 13):
        expected_x = (visualizer._fret_x(fret - 1) + visualizer._fret_x(fret)) / 2

        assert visualizer._fret_center_x(fret) == pytest.approx(expected_x)


def test_resize_to_width_preserves_aspect_ratio_and_layer_alignment(
    visualizer,
):
    original_neck = visualizer._neck_image.src

    assert visualizer.resize_to_width(900) is True

    expected_height = round(252 * 900 / 1180)

    assert visualizer.display_width == 900
    assert visualizer.display_height == expected_height
    assert visualizer.width == 900
    assert visualizer.height == expected_height

    for control in (
        visualizer._neck_image,
        visualizer._marker_image,
        visualizer._fretboard_stack,
    ):
        assert control.width == 900
        assert control.height == expected_height

    assert visualizer._neck_image.src is original_neck


def test_resize_to_width_does_not_update_when_dimensions_are_unchanged(
    visualizer,
):
    assert visualizer.resize_to_width(1180) is False
    assert visualizer.display_width == 1180


def test_resize_to_width_never_exceeds_original_width(visualizer):
    assert visualizer.resize_to_width(1400) is False
    assert visualizer.display_width == 1180


@pytest.mark.parametrize("width", [0, -1, True, 1.5])
def test_invalid_resize_width_is_rejected(visualizer, width):
    with pytest.raises(ValueError):
        visualizer.resize_to_width(width)


def test_target_string_is_highlighted_in_marker_svg(
    visualizer: FretboardVisualizer,
):
    string_number = visualizer._strings[0].string_number

    visualizer.set_highlights(target_string_number=string_number)

    svg = visualizer._marker_image.src

    assert f'stroke="{visualizer.TARGET}"' in svg
    assert 'stroke-width="6"' in svg
    assert 'stroke-width="3"' in svg


def test_target_string_highlight_can_be_cleared(
    visualizer: FretboardVisualizer,
):
    string_number = visualizer._strings[0].string_number

    visualizer.set_highlights(target_string_number=string_number)
    assert f'stroke="{visualizer.TARGET}"' in visualizer._marker_image.src

    visualizer.set_highlights(target_string_number=None)

    assert f'stroke="{visualizer.TARGET}"' not in visualizer._marker_image.src


@pytest.mark.parametrize("invalid_string_number", [99, True, False, 1.5, "1"])
def test_invalid_target_string_number_is_rejected(
    visualizer: FretboardVisualizer,
    invalid_string_number,
):
    with pytest.raises(ValueError):
        visualizer.set_highlights(target_string_number=invalid_string_number)


def test_constructor_can_show_intended_string_with_exact_target_note():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    visualizer = FretboardVisualizer(
        configuration,
        target_midi_number=64,
        target_string_number=2,
        end_fret=12,
        display_width=600,
    )

    assert visualizer._target_midi_number == 64
    assert visualizer._target_string_number == 2
    assert "#ffb300" in visualizer._marker_image.src



def test_fretboard_study_distinguishes_root_from_other_chord_tones(visualizer):
    visualizer.set_highlights(
        pitch_classes={0, 4, 7},
        root_pitch_class=0,
    )

    assert visualizer.ROOT in visualizer._marker_image.src
    assert visualizer.SCALE in visualizer._marker_image.src


def test_fretboard_rejects_invalid_root_pitch_class(visualizer):
    with pytest.raises(ValueError, match="root_pitch_class"):
        visualizer.set_highlights(root_pitch_class=12)



def test_fretboard_positions_can_be_selected_for_study():
    selected_notes = []
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    visualizer = FretboardVisualizer(
        configuration,
        on_note_selected=selected_notes.append,
    )

    assert len(visualizer._click_targets) == len(visualizer._positions)
    visualizer._select_note(64)

    assert selected_notes == [64]
