# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Test the Vocal Trainer exercise workflow controller."""

import pytest

from core.vocal_exercise_controller import (
    VocalExerciseController,
    VocalExerciseState,
)
from domain.vocal_training import VocalExerciseType, VocalistLevel
from dsp.vocal_analysis import VocalPitchAnalysis


class FakeAudioEngine:
    def __init__(self):
        self.listener = None
        self.listener_history = []

    def set_vocal_analysis_listener(self, listener):
        self.listener = listener
        self.listener_history.append(listener)

    def emit(self, result):
        if self.listener is not None:
            self.listener(result)


class FakeReferencePlayer:
    def __init__(self):
        self.reference = None
        self.on_complete = None

    def play(self, reference, on_complete=None):
        self.reference = reference
        self.on_complete = on_complete

    def complete(self):
        self.on_complete()


def make_analysis(midi_number=69):
    return VocalPitchAnalysis(
        frequency=440.0,
        midi_number=midi_number,
        note_name="A4",
        cents_deviation=0.0,
        confidence=0.99,
        rms_level=0.2,
        is_voiced=True,
        pitch_stability_cents=0.0,
        vibrato_rate_hz=0.0,
        vibrato_extent_cents=0.0,
    )


def make_controller(on_state_change=None):
    audio_engine = FakeAudioEngine()
    player = FakeReferencePlayer()
    controller = VocalExerciseController(
        audio_engine=audio_engine,
        reference_player=player,
        on_state_change=on_state_change,
    )
    return controller, audio_engine, player


def test_reference_must_finish_before_capture_begins():
    controller, audio_engine, player = make_controller()

    reference = controller.start_exercise(
        VocalExerciseType.PITCH_MATCHING,
        root_midi=69,
    )

    assert player.reference == reference
    assert controller.state == VocalExerciseState.PLAYING_REFERENCE
    assert audio_engine.listener is None

    player.complete()

    assert controller.state == VocalExerciseState.RECORDING
    assert callable(audio_engine.listener)


def test_shared_analysis_is_scored_after_recording_finishes():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()

    for _ in range(20):
        audio_engine.emit(make_analysis())

    score = controller.finish_exercise()

    assert score.exercise_type == VocalExerciseType.PITCH_MATCHING
    assert score.overall_score == 100.0
    assert score.pitch_accuracy_score == 100.0
    assert score.voiced_frame_count == 20
    assert controller.state == VocalExerciseState.SCORED
    assert audio_engine.listener is None
    assert controller.exercise_scores[VocalExerciseType.PITCH_MATCHING] == 100.0


def test_analysis_outside_recording_is_ignored():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    audio_engine.emit(make_analysis())
    player.complete()
    audio_engine.emit(make_analysis())

    score = controller.finish_exercise()

    assert score.total_frame_count == 1


def test_cannot_start_another_exercise_while_reference_is_playing():
    controller, _, _ = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)

    with pytest.raises(RuntimeError, match="already in progress"):
        controller.start_exercise(VocalExerciseType.SUSTAINED_NOTE, root_midi=69)


def test_cannot_start_another_exercise_while_recording():
    controller, _, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()

    with pytest.raises(RuntimeError, match="already in progress"):
        controller.start_exercise(VocalExerciseType.SUSTAINED_NOTE, root_midi=69)


def test_cancelled_reference_completion_cannot_start_capture_later():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    controller.cancel_exercise()
    player.complete()

    assert controller.state == VocalExerciseState.CANCELLED
    assert audio_engine.listener is None


def test_cancelled_recording_disables_listener_and_discards_attempt():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    audio_engine.emit(make_analysis())
    controller.cancel_exercise()

    assert controller.state == VocalExerciseState.CANCELLED
    assert audio_engine.listener is None
    assert controller.last_attempt is None
    assert controller.exercise_scores == {}


def test_retry_preserves_previously_completed_exercise_score():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    for _ in range(20):
        audio_engine.emit(make_analysis())
    controller.finish_exercise()
    previous_score = controller.exercise_scores[VocalExerciseType.PITCH_MATCHING]

    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    assert (
        controller.exercise_scores[VocalExerciseType.PITCH_MATCHING] == previous_score
    )


def test_assessment_reports_missing_required_exercises():
    controller, _, _ = make_controller()
    controller.exercise_scores[VocalExerciseType.PITCH_MATCHING] = 100.0

    result = controller.assess_level()

    assert not result.passed
    assert set(result.missing_exercises) == {
        VocalExerciseType.SUSTAINED_NOTE,
        VocalExerciseType.SCALE_SINGING,
    }
    assert controller.unlocked_level == VocalistLevel.FRESHMAN


def test_assessment_cannot_run_during_active_recording():
    controller, _, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()

    with pytest.raises(RuntimeError, match="active exercise"):
        controller.assess_level()


def test_state_changes_are_reported():
    states = []
    controller, _, player = make_controller(on_state_change=states.append)
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()

    assert states == [
        VocalExerciseState.PLAYING_REFERENCE,
        VocalExerciseState.RECORDING,
    ]


def test_locked_level_cannot_be_opened():
    with pytest.raises(ValueError, match="still locked"):
        VocalExerciseController(
            level=VocalistLevel.SOPHOMORE,
            unlocked_level=VocalistLevel.FRESHMAN,
            audio_engine=FakeAudioEngine(),
            reference_player=FakeReferencePlayer(),
        )


def test_exercise_outside_level_curriculum_is_rejected():
    controller, _, _ = make_controller()

    with pytest.raises(ValueError, match="selected level"):
        controller.start_exercise(VocalExerciseType.VIBRATO_CONTROL)
