# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
from types import SimpleNamespace
from unittest.mock import Mock

import flet as ft

from core.app_state import LivePitch, TrainerSubMode
from ui.views.trainer_view import TrainerView


def make_view(mode=TrainerSubMode.SINGLE_NOTE):
    view = TrainerView.__new__(TrainerView)
    ft.Container.__init__(view)
    view.app_state = SimpleNamespace(
        trainer_mode=mode,
        live_pitch=LivePitch(
            note_name="C4",
            midi_number=60,
            cents_deviation=0.0,
            is_silent=False,
        ),
        target_midi_number=60,
        target_note_name="C4",
        target_chord_name="C Major",
        target_scale_name="C Major",
        hold_duration_sec=0.8,
        record_attempt=Mock(),
        notify_view_changed=Mock(),
    )
    view.audio_engine = SimpleNamespace(
        get_active_strum_pcs=Mock(return_value=set()),
        get_accumulated_arpeggio_pcs=Mock(return_value=set()),
        clear_arpeggio_buffer=Mock(),
    )
    view.last_advance_time = 0.0
    view.in_tune_start_time = 0.0
    view._advance_target = Mock()
    return view


def test_single_note_requires_full_hold_duration(monkeypatch):
    view = make_view()
    clock = [10.0]
    monkeypatch.setattr(
        "ui.views.trainer_view.time.monotonic",
        lambda: clock[0],
    )

    view._evaluate_auto_advance()
    assert view.in_tune_start_time == 10.0
    assert view.app_state.record_attempt.call_count == 0

    clock[0] = 10.79
    view._evaluate_auto_advance()
    assert view.app_state.record_attempt.call_count == 0

    clock[0] = 10.81
    view._evaluate_auto_advance()

    view.app_state.record_attempt.assert_called_once_with(
        is_correct=True,
        target_name="C4",
    )
    view._advance_target.assert_called_once()
    assert view.in_tune_start_time == 0.0


def test_wrong_pitch_resets_single_note_hold_timer(monkeypatch):
    view = make_view()
    clock = [20.0]
    monkeypatch.setattr(
        "ui.views.trainer_view.time.monotonic",
        lambda: clock[0],
    )

    view._evaluate_auto_advance()
    assert view.in_tune_start_time == 20.0

    view.app_state.live_pitch = LivePitch(
        note_name="C#4",
        midi_number=61,
        cents_deviation=0.0,
        is_silent=False,
    )
    clock[0] = 20.4
    view._evaluate_auto_advance()
    assert view.in_tune_start_time == 0.0

    view.app_state.live_pitch = LivePitch(
        note_name="C4",
        midi_number=60,
        cents_deviation=0.0,
        is_silent=False,
    )
    clock[0] = 20.8
    view._evaluate_auto_advance()
    assert view.in_tune_start_time == 20.8

    clock[0] = 21.5
    view._evaluate_auto_advance()
    assert view.app_state.record_attempt.call_count == 0

    clock[0] = 21.61
    view._evaluate_auto_advance()
    view.app_state.record_attempt.assert_called_once()


def test_scale_recognition_records_one_attempt_after_full_sequence(monkeypatch):
    view = make_view(TrainerSubMode.SCALE_RECOGNITION)
    view._scale_sequence_midi = [60, 62, 64]
    view._scale_step_index = 0
    clock = [30.0]
    monkeypatch.setattr(
        "ui.views.trainer_view.time.monotonic",
        lambda: clock[0],
    )

    for index, midi_number in enumerate(view._scale_sequence_midi):
        view.app_state.live_pitch = LivePitch(
            note_name=f"note-{midi_number}",
            midi_number=midi_number,
            cents_deviation=0.0,
            is_silent=False,
        )
        view.app_state.target_midi_number = midi_number
        view._evaluate_auto_advance()

        clock[0] += 0.81
        view._evaluate_auto_advance()

        if index < 2:
            assert view.app_state.record_attempt.call_count == 0
            assert view._scale_step_index == index + 1

    view.app_state.record_attempt.assert_called_once_with(
        is_correct=True,
        target_name="Scale: C Major",
    )
    view._advance_target.assert_called_once()
    assert view._scale_step_index == 3



def test_single_note_mode_highlights_target_string():
    view = make_view()
    view.app_state.target_string_num = 3
    view.app_state.target_chord_pcs = set()
    view.fretboard_visualizer = Mock()

    view._refresh_fretboard_highlights()

    kwargs = view.fretboard_visualizer.set_highlights.call_args.kwargs

    assert kwargs["target_string_number"] == 3


def test_scale_recognition_does_not_highlight_target_string():
    view = make_view(TrainerSubMode.SCALE_RECOGNITION)
    view._scale_sequence_midi = [60, 62, 64]
    view.app_state.target_string_num = 3
    view.app_state.target_chord_pcs = set()
    view.fretboard_visualizer = Mock()

    view._refresh_fretboard_highlights()

    kwargs = view.fretboard_visualizer.set_highlights.call_args.kwargs

    assert kwargs["target_string_number"] is None


def test_strummed_chord_mode_does_not_highlight_target_string():
    view = make_view(TrainerSubMode.STRUMMED_CHORD)
    view.app_state.target_string_num = 3
    view.app_state.target_chord_pcs = {0, 4, 7}
    view.fretboard_visualizer = Mock()

    view._refresh_fretboard_highlights()

    kwargs = view.fretboard_visualizer.set_highlights.call_args.kwargs

    assert kwargs["target_string_number"] is None
    assert kwargs["pitch_classes"] == {0, 4, 7}
