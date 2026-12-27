# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for the Keyboard Study view."""

from types import SimpleNamespace

from core.app_state import ActiveViewMode
from ui.views.keyboard_view import KeyboardView


def test_keyboard_study_is_registered_as_an_application_view():
    assert ActiveViewMode.STUDY.value == "STUDY"


def test_keyboard_view_starts_with_a_61_key_keyboard():
    view = KeyboardView()

    assert view.configuration.key_count == 61
    assert len(view.keyboard.key_controls) == 61
    assert view.selected_note_text.value == "C4"
    assert [option.key for option in view.size_dropdown.options] == ["37", "61", "73", "88"]
    assert view.selected_note_details.value == "MIDI note 60 · Middle C"


def test_keyboard_size_selection_rebuilds_the_keyboard(monkeypatch):
    view = KeyboardView()
    monkeypatch.setattr(view, "update", lambda: None)

    view._on_keyboard_size_changed(
        SimpleNamespace(control=SimpleNamespace(value="88"))
    )

    assert view.configuration.key_count == 88
    assert len(view.keyboard.key_controls) == 88
    assert view.range_text.value == "88 keys (A0–C8)"
    assert view.selected_midi_number == 60


def test_keyboard_note_selection_updates_the_note_summary(monkeypatch):
    view = KeyboardView()
    monkeypatch.setattr(view, "update", lambda: None)

    view._on_note_selected(69)

    assert view.selected_midi_number == 69
    assert view.selected_note_text.value == "A4"
    assert view.selected_note_details.value == "MIDI note 69"


def test_keyboard_size_selection_preserves_a_note_in_the_new_range(monkeypatch):
    view = KeyboardView()
    monkeypatch.setattr(view, "update", lambda: None)
    view._on_note_selected(100)

    view._on_keyboard_size_changed(
        SimpleNamespace(control=SimpleNamespace(value="37"))
    )

    assert view.selected_midi_number == 72
    assert view.selected_note_text.value == "C5"



def test_study_view_exposes_material_and_trainer_controls():
    view = KeyboardView()

    assert [option.key for option in view.study_mode_dropdown.options] == [
        "Keyboard",
        "Fretboard",
    ]
    assert [option.key for option in view.material_dropdown.options] == [
        "Single Notes",
        "Scales",
        "Chords",
        "Arpeggios",
    ]
    assert view.btn_practice.content.value == "Practice in Trainer"


def test_study_scale_selection_highlights_scale_pitch_classes():
    view = KeyboardView()
    view.selected_material_type = "Scales"
    view.selected_quality = "Major"
    view.quality_dropdown.visible = True
    view._refresh_study_material()

    assert view.app_state.study_pitch_classes == {0, 2, 4, 5, 7, 9, 11}
    assert view.keyboard.root_pitch_class == 0
    assert view.keyboard.highlighted_pitch_classes == {0, 2, 4, 5, 7, 9, 11}
