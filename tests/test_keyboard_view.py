# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for the unified Study view."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from core.app_state import ActiveViewMode, AppState
from domain.instrument_definitions import get_standard_configuration
from dsp.sample_player import SamplePlayer
from ui.components.modals.instrument_modal import InstrumentModal
from ui.views.keyboard_view import KeyboardView


def test_keyboard_study_is_registered_as_an_application_view():
    assert ActiveViewMode.STUDY.value == "STUDY"


def test_keyboard_view_starts_with_a_61_key_keyboard():
    view = KeyboardView()

    assert view.configuration.key_count == 61
    assert len(view.keyboard.key_controls) == 61
    assert view.selected_note_text.value == "C4"
    assert view.selected_note_details.value == "MIDI note 60 · Middle C"


def test_study_selection_panel_is_compact_and_aligned_with_configuration():
    view = KeyboardView()
    header = view.content.controls[1]

    assert view.selection_panel.width == 300
    assert view.selection_summary.width == 300
    assert view.selection_summary.controls == [
        view.range_text,
        view.selection_panel,
    ]
    assert header.controls[0].width is None
    assert header.controls[1] is view.selection_summary
    assert header.alignment.value == "center"

    title_header = view.content.controls[0]
    assert title_header.horizontal_alignment.value == "center"
    assert view.txt_title.text_align.value == "center"
    assert view.description.text_align.value == "center"


def test_instrument_display_and_trainer_button_are_centered_below():
    view = KeyboardView()
    instrument_heading_row = view.content.controls[2]
    instrument_row = view.content.controls[3]
    practice_row = view.content.controls[4]

    assert len(instrument_heading_row.controls) == 1
    assert instrument_heading_row.controls[0].value == "Instrument"
    assert instrument_heading_row.width == float("inf")
    assert instrument_heading_row.alignment.value == "center"
    assert instrument_row.controls == [view.instrument_display]
    assert instrument_row.width == float("inf")
    assert instrument_row.alignment.value == "center"
    assert practice_row.controls == [view.btn_practice]
    assert practice_row.width == float("inf")
    assert practice_row.alignment.value == "center"
    assert view.btn_practice.width == 190
    assert view.btn_practice.height == 42
    assert view.content.controls.index(practice_row) > view.content.controls.index(
        instrument_row
    )


def test_study_instrument_designation_updates_for_keyboard_and_fretboard():
    view = KeyboardView()
    configuration = view.app_state.instrument_configuration

    view._update_instrument_designation("Fretboard")

    assert view.range_text.value == (
        f"{configuration.instrument_type.value} · "
        f"{configuration.string_count} strings · {configuration.tuning_name}"
    )

    view._update_instrument_designation("Keyboard")

    assert view.range_text.value == view.configuration.name


def test_keyboard_note_selection_plays_and_updates_the_note_summary(monkeypatch):
    sample_player = MagicMock()
    monkeypatch.setattr(
        SamplePlayer,
        "get_shared_instance",
        classmethod(lambda cls: sample_player),
    )
    view = KeyboardView()
    monkeypatch.setattr(view, "update", lambda: None)

    view._on_note_selected(69)

    sample_player.play_midi_note.assert_called_once_with(69, duration_sec=1.2)
    assert view.selected_midi_number == 69
    assert view.selected_note_text.value == "A4"
    assert view.selected_note_details.value == "MIDI note 69"


def test_keyboard_sizes_are_configured_in_the_shared_modal():
    modal = InstrumentModal()

    assert [option.key for option in modal.keyboard_size_dropdown.options] == [
        "37",
        "61",
        "73",
        "88",
    ]


def test_config_modal_switches_between_keyboard_and_fretboard_settings():
    modal = InstrumentModal()

    assert modal.study_mode_dropdown.value in ("Keyboard", "Fretboard")
    assert [option.key for option in modal.study_mode_dropdown.options] == [
        "Keyboard",
        "Fretboard",
    ]
    assert modal.keyboard_size_dropdown.visible == (
        modal.study_mode_dropdown.value == "Keyboard"
    )
    assert modal.instrument_dropdown.visible == (
        modal.study_mode_dropdown.value == "Fretboard"
    )


def test_config_modal_supports_seven_string_guitar(monkeypatch):
    modal = InstrumentModal()
    monkeypatch.setattr(modal, "update", lambda: None)
    modal.study_mode_dropdown.value = "Fretboard"
    modal._update_mode_visibility()

    modal._on_string_count_changed(SimpleNamespace(control=SimpleNamespace(value="7")))

    assert modal.string_count == 7
    assert len(modal.string_fields) == 7
    assert modal.tuning_mode.value == "custom"


def test_fretboard_scale_range_keeps_the_upper_root_octave_available(monkeypatch):
    app_state = AppState.get_instance()
    monkeypatch.setattr(app_state, "study_instrument_mode", "Fretboard")
    monkeypatch.setattr(
        app_state,
        "instrument_configuration",
        get_standard_configuration("Guitar"),
    )
    monkeypatch.setattr(app_state, "study_material_type", "Scales")
    monkeypatch.setattr(app_state, "study_root_note", "D")
    monkeypatch.setattr(app_state, "study_material_quality", "Major")
    monkeypatch.setattr(app_state, "study_pitch_classes", {2, 4, 6, 7, 9, 11, 1})
    monkeypatch.setattr(app_state, "study_root_midi_number", 74)

    view = KeyboardView()
    view.selected_midi_number = 74
    view._refresh_study_material(preserve_selected_note=True)

    assert view.selected_midi_number == 74


def test_study_size_change_resizes_keyboard_to_available_width(monkeypatch):
    view = KeyboardView()
    monkeypatch.setattr(view.app_state, "study_instrument_mode", "Keyboard")
    resized_widths = []
    monkeypatch.setattr(
        view.keyboard,
        "resize_to_width",
        lambda width: resized_widths.append(width),
    )

    view._on_size_change(SimpleNamespace(width=400))

    assert resized_widths == [344.0]
    assert view._last_display_width == 344.0


def test_study_size_change_resizes_fretboard_to_available_width(monkeypatch):
    view = KeyboardView()
    monkeypatch.setattr(view.app_state, "study_instrument_mode", "Fretboard")
    resized_widths = []
    monkeypatch.setattr(
        view.fretboard_visualizer,
        "resize_to_width",
        lambda width: resized_widths.append(width),
    )

    view._on_size_change(SimpleNamespace(width=400))

    assert resized_widths == [344]
    assert view._last_display_width == 344.0
