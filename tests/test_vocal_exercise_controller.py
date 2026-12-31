# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test the Vocal Trainer exercise workflow controller."""

import pytest

from core.vocal_exercise_controller import (
    VocalExerciseController,
    VocalExerciseState,
)
from domain.vocal_reference import VocalScaleDirection, VocalScaleLength
from domain.vocal_training import VocalExerciseType, VocalistLevel, get_curriculum
from domain.vocal_analysis_data import VocalPitchAnalysis


class FakeAudioEngine:
    def __init__(self):
        self.listener = None
        self.listener_history = []
        self.is_running = True

    def set_vocal_analysis_listener(self, listener):
        self.listener = listener
        self.listener_history.append(listener)

    def emit(self, result):
        if self.listener is not None:
            self.listener(result)


class FakePlaybackHandle:
    def __init__(self):
        self.cancelled = False

    def cancel(self):
        self.cancelled = True


class FakeReferencePlayer:
    def __init__(self):
        self.reference = None
        self.on_complete = None
        self.on_error = None
        self.handle = FakePlaybackHandle()

    def play(self, reference, on_complete=None, on_error=None):
        self.reference = reference
        self.on_complete = on_complete
        self.on_error = on_error
        return self.handle

    def cancel(self, handle):
        handle.cancel()

    def complete(self):
        self.on_complete()

    def fail(self, error):
        self.on_error(error)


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


def make_controller(on_state_change=None, on_analysis=None, callback_dispatcher=None):
    audio_engine = FakeAudioEngine()
    player = FakeReferencePlayer()
    controller = VocalExerciseController(
        audio_engine=audio_engine,
        reference_player=player,
        on_state_change=on_state_change,
        on_analysis=on_analysis,
        callback_dispatcher=callback_dispatcher,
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
    assert (
        controller.exercise_scores[
            (VocalistLevel.FRESHMAN, VocalExerciseType.PITCH_MATCHING)
        ]
        == 100.0
    )


def test_analysis_callback_is_dispatched_after_shared_result_is_recorded():
    dispatched = []
    observed = []
    controller, audio_engine, player = make_controller(
        on_analysis=observed.append,
        callback_dispatcher=dispatched.append,
    )
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    result = make_analysis()

    audio_engine.emit(result)

    assert observed == []
    assert len(dispatched) == 1
    assert len(controller.session._analyses) == 1
    dispatched[0]()
    assert observed == [result]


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

    assert player.handle.cancelled
    assert controller.state == VocalExerciseState.CANCELLED
    assert audio_engine.listener is None


def test_reference_playback_failure_returns_controller_to_idle():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)

    player.fail(RuntimeError("output device unavailable"))

    assert controller.state == VocalExerciseState.IDLE
    assert controller.active_reference is None
    assert controller.last_error == "output device unavailable"
    assert audio_engine.listener is None


def test_capture_does_not_start_when_audio_engine_is_stopped():
    controller, audio_engine, player = make_controller()
    audio_engine.is_running = False
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)

    player.complete()

    assert controller.state == VocalExerciseState.IDLE
    assert audio_engine.listener is None
    assert "not running" in controller.last_error


def test_scoring_failure_still_detaches_listener_and_restores_idle(monkeypatch):
    import core.vocal_exercise_controller as controller_module

    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    for _ in range(4):
        audio_engine.emit(make_analysis())

    def fail_scoring(*_args, **_kwargs):
        raise RuntimeError("scoring failed")

    monkeypatch.setattr(controller_module, "score_vocal_attempt", fail_scoring)

    with pytest.raises(RuntimeError, match="scoring failed"):
        controller.finish_exercise()

    assert audio_engine.listener is None
    assert controller.state == VocalExerciseState.IDLE
    assert controller.last_attempt is not None
    assert controller.exercise_scores == {}


def test_state_callback_can_be_dispatched_to_ui_event_loop():
    dispatched = []
    states = []
    controller, _, player = make_controller(on_state_change=states.append)
    controller.callback_dispatcher = dispatched.append

    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()

    assert states == []
    assert len(dispatched) == 2
    for callback in dispatched:
        callback()
    assert states == [VocalExerciseState.RECORDING]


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
    previous_score = controller.exercise_scores[
        (VocalistLevel.FRESHMAN, VocalExerciseType.PITCH_MATCHING)
    ]

    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    assert (
        controller.exercise_scores[
            (VocalistLevel.FRESHMAN, VocalExerciseType.PITCH_MATCHING)
        ]
        == previous_score
    )


def test_lower_scoring_retry_does_not_replace_best_exercise_score():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    for _ in range(20):
        audio_engine.emit(make_analysis(midi_number=69))
    controller.finish_exercise()

    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    for _ in range(20):
        audio_engine.emit(make_analysis(midi_number=70))
    retry_score = controller.finish_exercise()

    assert retry_score.overall_score == 0.0
    assert (
        controller.exercise_scores[
            (VocalistLevel.FRESHMAN, VocalExerciseType.PITCH_MATCHING)
        ]
        == 100.0
    )


def test_assessment_ignores_scores_from_other_levels():
    controller = VocalExerciseController(
        audio_engine=FakeAudioEngine(),
        reference_player=FakeReferencePlayer(),
        level=VocalistLevel.SOPHOMORE,
        unlocked_level=VocalistLevel.SOPHOMORE,
    )
    sophomore_exercise = next(
        iter(get_curriculum(VocalistLevel.SOPHOMORE).required_exercises)
    )
    controller.exercise_scores[(VocalistLevel.FRESHMAN, sophomore_exercise)] = 100.0

    result = controller.assess_level()

    assert not result.passed
    assert result.overall_score == 0.0
    assert (
        result.missing_exercises
        == get_curriculum(VocalistLevel.SOPHOMORE).required_exercises
    )


def test_assessment_reports_missing_required_exercises():
    controller, _, _ = make_controller()
    controller.exercise_scores[
        (VocalistLevel.FRESHMAN, VocalExerciseType.PITCH_MATCHING)
    ] = 100.0

    result = controller.assess_level()

    assert not result.passed
    assert set(result.missing_exercises) == {
        VocalExerciseType.SUSTAINED_NOTE,
        VocalExerciseType.TWO_PITCH_MATCHING,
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


@pytest.mark.parametrize(
    ("length", "direction", "expected"),
    [
        (
            VocalScaleLength.FIVE_NOTE,
            VocalScaleDirection.ASCENDING,
            (60, 62, 64, 65, 67),
        ),
        (
            VocalScaleLength.FULL_OCTAVE,
            VocalScaleDirection.DESCENDING,
            (72, 70, 68, 67, 65, 63, 61, 60),
        ),
    ],
)
def test_controller_forwards_scale_length_and_direction(length, direction, expected):
    controller, _, _ = make_controller()

    reference = controller.start_exercise(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60 if direction == VocalScaleDirection.ASCENDING else 72,
        scale_length=length,
        scale_direction=direction,
    )

    assert reference.target_midi_notes == expected
    assert reference.scale_length == length
    assert reference.scale_direction == direction


def test_queued_analysis_callback_is_discarded_after_cancellation():
    dispatched = []
    observed = []
    controller, audio_engine, player = make_controller(
        on_analysis=observed.append,
        callback_dispatcher=dispatched.append,
    )
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    audio_engine.emit(make_analysis())

    assert len(dispatched) == 1
    controller.cancel_exercise()
    dispatched[0]()

    assert observed == []


def test_queued_analysis_callback_is_discarded_after_finish():
    dispatched = []
    observed = []
    controller, audio_engine, player = make_controller(
        on_analysis=observed.append,
        callback_dispatcher=dispatched.append,
    )
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    audio_engine.emit(make_analysis())

    controller.finish_exercise()
    dispatched[0]()

    assert observed == []


def test_vocal_listener_is_attached_for_recording_and_detached_on_finish():
    controller, audio_engine, player = make_controller()
    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)

    assert audio_engine.listener_history == []

    player.complete()
    assert callable(audio_engine.listener)
    assert len(audio_engine.listener_history) == 1

    for _ in range(5):
        audio_engine.emit(make_analysis())
    controller.finish_exercise()

    assert audio_engine.listener is None
    assert audio_engine.listener_history == [audio_engine.listener_history[0], None]
    assert callable(audio_engine.listener_history[0])


def test_assessment_can_be_restricted_to_persisted_scores():
    controller, _, _ = make_controller()
    controller.exercise_scores[
        (VocalistLevel.FRESHMAN, VocalExerciseType.PITCH_MATCHING)
    ] = 100.0

    result = controller.assess_level(exercise_scores={})

    assert result.passed is False
    assert (
        result.missing_exercises
        == get_curriculum(VocalistLevel.FRESHMAN).required_exercises
    )


def test_queued_state_callbacks_from_cancelled_attempt_are_ignored():
    dispatched = []
    states = []
    controller, _audio_engine, player = make_controller(
        on_state_change=states.append,
        callback_dispatcher=dispatched.append,
    )

    controller.start_exercise(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    player.complete()
    controller.cancel_exercise()

    for callback in dispatched:
        callback()

    assert states == [VocalExerciseState.CANCELLED]
