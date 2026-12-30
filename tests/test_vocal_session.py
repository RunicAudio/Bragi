# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test the Vocal Trainer exercise session controller."""

import pytest

from domain.vocal_session import (
    VocalExercisePlan,
    VocalSessionState,
    VocalTrainingSession,
)
from domain.vocal_training import VocalExerciseType, VocalistLevel
from domain.vocal_analysis_data import VocalPitchAnalysis


def make_session() -> VocalTrainingSession:
    return VocalTrainingSession()


def make_analysis(*, voiced: bool = True) -> VocalPitchAnalysis:
    return VocalPitchAnalysis(
        frequency=440.0 if voiced else 0.0,
        midi_number=69 if voiced else -1,
        note_name="A4" if voiced else "--",
        confidence=0.99 if voiced else 0.0,
        rms_level=0.2 if voiced else 0.0,
        is_voiced=voiced,
    )


def make_plan(
    exercise_type: VocalExerciseType = VocalExerciseType.PITCH_MATCHING,
) -> VocalExercisePlan:
    if exercise_type == VocalExerciseType.SCALE_SINGING:
        return VocalExercisePlan(
            exercise_type,
            (69, 71),
            target_duration_seconds=1.5,
            note_duration_seconds=0.55,
            gap_seconds=0.12,
        )
    return VocalExercisePlan(exercise_type, (69,), target_duration_seconds=1.5)


def test_session_starts_idle_at_freshman_level():
    session = make_session()

    assert session.level == VocalistLevel.FRESHMAN
    assert session.state == VocalSessionState.IDLE
    assert session.active_plan is None


def test_locked_level_cannot_be_started():
    with pytest.raises(ValueError, match="still locked"):
        VocalTrainingSession(
            level=VocalistLevel.SOPHOMORE,
            unlocked_level=VocalistLevel.FRESHMAN,
        )


def test_rejects_invalid_level_types():
    with pytest.raises(TypeError, match="VocalistLevel"):
        VocalTrainingSession(level=1)


def test_session_does_not_own_or_construct_a_dsp_analyzer():
    session = VocalTrainingSession()

    assert not hasattr(session, "analyzer")


@pytest.mark.parametrize(
    "exercise_type",
    [
        VocalExerciseType.PITCH_MATCHING,
        VocalExerciseType.SUSTAINED_NOTE,
        VocalExerciseType.SCALE_SINGING,
    ],
)
def test_accepts_each_freshman_curriculum_exercise(exercise_type):
    session = make_session()
    session.begin_exercise(make_plan(exercise_type), started_at=10.0)

    assert session.state == VocalSessionState.ACTIVE
    assert session.active_plan.exercise_type == exercise_type


def test_rejects_exercise_outside_selected_curriculum():
    session = make_session()

    with pytest.raises(ValueError, match="not part"):
        session.begin_exercise(make_plan(VocalExerciseType.VIBRATO_CONTROL))


@pytest.mark.parametrize(
    "plan",
    [
        None,
        object(),
    ],
)
def test_rejects_invalid_exercise_plan(plan):
    with pytest.raises(TypeError, match="VocalExercisePlan"):
        make_session().begin_exercise(plan)


@pytest.mark.parametrize(
    "notes",
    [
        (),
        (-1,),
        (128,),
        (69.0,),
        (True,),
    ],
)
def test_rejects_invalid_target_notes(notes):
    with pytest.raises(ValueError, match="Target MIDI notes"):
        VocalExercisePlan(VocalExerciseType.PITCH_MATCHING, notes)


@pytest.mark.parametrize("duration", [0, -1, float("nan"), float("inf"), True])
def test_rejects_invalid_target_duration(duration):
    with pytest.raises(ValueError, match="Target duration"):
        VocalExercisePlan(
            VocalExerciseType.PITCH_MATCHING,
            (69,),
            target_duration_seconds=duration,
        )


def test_multi_note_plan_requires_note_timing_information():
    with pytest.raises(ValueError, match="Multi-note exercises require"):
        VocalExercisePlan(
            VocalExerciseType.INTERVAL_SINGING,
            (60, 67),
        )


def test_multi_note_plan_accepts_note_timing_information():
    plan = VocalExercisePlan(
        VocalExerciseType.INTERVAL_SINGING,
        (60, 67),
        target_duration_seconds=1.95,
        note_duration_seconds=0.85,
        gap_seconds=0.25,
    )

    assert plan.note_duration_seconds == 0.85
    assert plan.gap_seconds == 0.25


def test_cannot_record_analysis_without_active_exercise():
    with pytest.raises(RuntimeError, match="No active"):
        make_session().record_analysis(make_analysis(), timestamp=10.1)


def test_records_analysis_results_without_processing_pcm():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    result = make_analysis()

    session.record_analysis(result, timestamp=10.1)
    attempt = session.finish_exercise(completed_at=10.2)

    assert attempt.analyses == (result,)
    assert attempt.analysis_timestamps == (10.1,)
    assert attempt.voiced_frame_count == 1


def test_finish_returns_immutable_attempt_with_timing_and_frames():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    session.record_analysis(make_analysis(), timestamp=10.1)
    session.record_analysis(make_analysis(voiced=False), timestamp=10.2)

    attempt = session.finish_exercise(completed_at=11.0)

    assert attempt.level == VocalistLevel.FRESHMAN
    assert attempt.exercise_type == VocalExerciseType.PITCH_MATCHING
    assert attempt.target_midi_notes == (69,)
    assert attempt.target_duration_seconds == 1.5
    assert attempt.started_at == 10.0
    assert attempt.completed_at == 11.0
    assert attempt.elapsed_seconds == 1.0
    assert len(attempt.analyses) == 2
    assert attempt.analysis_timestamps == (10.1, 10.2)
    assert attempt.voiced_frame_count == 1
    assert session.state == VocalSessionState.EXERCISE_COMPLETE


def test_cannot_finish_without_active_exercise():
    with pytest.raises(RuntimeError, match="No active"):
        make_session().finish_exercise()


def test_cannot_start_second_exercise_while_one_is_active():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)

    with pytest.raises(RuntimeError, match="already active"):
        session.begin_exercise(make_plan(), started_at=11.0)


def test_can_start_next_attempt_after_finishing_previous_attempt():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    session.finish_exercise(completed_at=11.0)
    session.begin_exercise(make_plan(), started_at=12.0)

    assert session.state == VocalSessionState.ACTIVE


def test_rejects_non_finite_start_timestamp():
    with pytest.raises(ValueError, match="started_at"):
        make_session().begin_exercise(make_plan(), started_at=float("nan"))


def test_rejects_backwards_frame_timestamps():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    session.record_analysis(make_analysis(), timestamp=10.2)

    with pytest.raises(ValueError, match="move backwards"):
        session.record_analysis(make_analysis(), timestamp=10.1)


def test_rejects_completion_before_last_frame():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    session.record_analysis(make_analysis(), timestamp=10.2)

    with pytest.raises(ValueError, match="precede"):
        session.finish_exercise(completed_at=10.1)


def test_cancel_discards_attempt_and_resets_state():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    session.record_analysis(make_analysis(), timestamp=10.1)
    session.cancel_exercise()

    assert session.state == VocalSessionState.CANCELLED
    assert session.active_plan is None
    assert session._analyses == []
    assert session._analysis_timestamps == []


def test_reset_returns_cancelled_session_to_idle():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    session.cancel_exercise()
    session.reset()

    assert session.state == VocalSessionState.IDLE
    assert session.active_plan is None


def test_active_session_must_be_finished_or_cancelled_before_reset():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)

    with pytest.raises(RuntimeError, match="Finish or cancel"):
        session.reset()


def test_cannot_cancel_when_no_exercise_is_active():
    with pytest.raises(RuntimeError, match="No active"):
        make_session().cancel_exercise()


def test_records_analysis_from_shared_audio_engine_without_reprocessing_pcm():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)
    analysis = VocalPitchAnalysis(
        frequency=440.0,
        midi_number=69,
        note_name="A4",
        cents_deviation=0.0,
        confidence=0.99,
        rms_level=0.2,
        is_voiced=True,
        pitch_stability_cents=0.0,
        vibrato_rate_hz=0.0,
        vibrato_extent_cents=0.0,
    )

    session.record_analysis(analysis, timestamp=10.1)
    attempt = session.finish_exercise(completed_at=10.2)

    assert attempt.analyses == (analysis,)
    assert attempt.analysis_timestamps == (10.1,)
    assert attempt.voiced_frame_count == 1


def test_record_analysis_rejects_invalid_result_and_timestamps():
    session = make_session()
    session.begin_exercise(make_plan(), started_at=10.0)

    with pytest.raises(TypeError, match="VocalPitchAnalysis"):
        session.record_analysis(object(), timestamp=10.1)

    with pytest.raises(ValueError, match="finite"):
        session.record_analysis(
            VocalPitchAnalysis(
                frequency=440.0,
                midi_number=69,
                note_name="A4",
                cents_deviation=0.0,
                confidence=0.99,
                rms_level=0.2,
                is_voiced=True,
                pitch_stability_cents=0.0,
                vibrato_rate_hz=0.0,
                vibrato_extent_cents=0.0,
            ),
            timestamp=float("nan"),
        )
