# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for the Trainer hint modal."""

from types import SimpleNamespace

from core.app_state import AppState, TrainerSubMode
from domain.chord_theory import explain_chord
from domain.instrument_definitions import (
    InstrumentType,
    get_standard_configuration,
)
from ui.components.fretboard_visualizer import FretboardVisualizer
from ui.components.modals.hint_modal import HintModal


def test_single_note_hint_map_shows_exact_target_note_and_string():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    modal = HintModal.__new__(HintModal)
    modal.app_state = SimpleNamespace(
        target_note_name="E4",
        target_midi_number=64,
        target_string_num=2,
        instrument_configuration=configuration,
    )

    content = modal._build_single_note_content()

    visualizer = next(
        control
        for control in content.controls
        if isinstance(control, FretboardVisualizer)
    )

    assert visualizer._target_midi_number == 64
    assert visualizer._target_string_number == 2
    assert visualizer._highlighted_pitch_classes == {4}


def test_scale_hint_map_shows_all_scale_tones_and_current_target_note():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    modal = HintModal.__new__(HintModal)
    modal.app_state = SimpleNamespace(
        target_scale_name="C Major",
        target_note_name="E4",
        target_midi_number=64,
        instrument_configuration=configuration,
    )

    content = modal._build_scale_content()
    visualizer = next(
        control
        for control in content.controls
        if isinstance(control, FretboardVisualizer)
    )

    assert visualizer._highlighted_pitch_classes == {0, 2, 4, 5, 7, 9, 11}
    assert visualizer._target_midi_number == 64
    assert visualizer.content.scale_enabled is True
    assert visualizer.content.pan_enabled is True
    assert any(
        "Zoom" in control.value and "drag" in control.value
        for control in content.controls
        if hasattr(control, "value") and isinstance(control.value, str)
    )


def test_chord_hint_map_shows_all_chord_tones_before_answer_reveal():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    modal = HintModal.__new__(HintModal)
    modal.app_state = SimpleNamespace(
        target_chord_name="C Major",
        instrument_configuration=configuration,
    )
    modal.is_arpeggio = False
    modal._chord_explanation = explain_chord("C", "Major")

    content = modal._build_chord_intro()
    visualizer = next(
        control
        for control in content.controls
        if isinstance(control, FretboardVisualizer)
    )
    visible_text = [
        control.value
        for control in content.controls
        if hasattr(control, "value") and isinstance(control.value, str)
    ]

    assert visualizer._highlighted_pitch_classes == {0, 4, 7}
    assert any("Chord notes are highlighted in cyan" in text for text in visible_text)
    assert "C · E · G." not in visible_text
    assert (
        "Target: identify the chord root and quality from the exercise." in visible_text
    )


def test_arpeggio_hint_map_shows_all_arpeggio_tones():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    modal = HintModal.__new__(HintModal)
    modal.app_state = SimpleNamespace(
        target_chord_name="A Minor",
        instrument_configuration=configuration,
    )
    modal.is_arpeggio = True
    modal._chord_explanation = explain_chord("A", "Minor")

    content = modal._build_chord_intro()
    visualizer = next(
        control
        for control in content.controls
        if isinstance(control, FretboardVisualizer)
    )
    visible_text = [
        control.value
        for control in content.controls
        if hasattr(control, "value") and isinstance(control.value, str)
    ]

    assert visualizer._highlighted_pitch_classes == {9, 0, 4}
    assert any(
        "Arpeggio notes are highlighted in cyan" in text for text in visible_text
    )
    assert "A · C · E." not in visible_text


def test_chord_hint_title_does_not_reveal_the_target_answer(monkeypatch):
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    app_state = SimpleNamespace(
        trainer_mode=TrainerSubMode.STRUMMED_CHORD,
        target_chord_name="C Major",
        instrument_configuration=configuration,
    )
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )

    modal = HintModal()

    assert modal.title.controls[1].value == "Hint & Theory: Chord Challenge"
    assert "C Major" not in modal.title.controls[1].value



def test_hint_modal_content_is_viewport_constrained_and_scrollable():
    import flet as ft

    content = HintModal._scrollable(ft.Text("Scrollable hint content"))

    assert content.width == 650
    assert content.height == 500
    assert content.max_width == 650
    assert content.max_height == 500
    assert content.content.scroll == ft.ScrollMode.AUTO
