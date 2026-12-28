# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
import random

import pytest

from core.app_state import AppState
from core.ear_training_session import EarTrainingSession
from domain.ear_training_engine import (
    EarTrainingLevel,
    EarTrainingQuestionGenerator,
    ExerciseType,
)
from storage.db_manager import DatabaseManager


@pytest.fixture
def session_context(tmp_path, monkeypatch):
    db_file = tmp_path / "test_bragi.db"

    monkeypatch.setattr(
        "storage.db_manager.get_db_path",
        lambda: db_file,
    )

    db = DatabaseManager()

    monkeypatch.setattr(
        DatabaseManager,
        "get_instance",
        classmethod(lambda cls: db),
    )

    app_state = AppState()

    sample_player = FakeSamplePlayer()

    generator = EarTrainingQuestionGenerator(rng=random.Random(42))

    session = EarTrainingSession(
        app_state=app_state,
        sample_player=sample_player,
        question_generator=generator,
    )

    return {
        "db": db,
        "app_state": app_state,
        "sample_player": sample_player,
        "session": session,
    }


class PlaybackOptions(dict):
    """Keep callback options inspectable without changing legacy argument checks."""

    def __eq__(self, other):
        callbacks = {"on_complete", "on_error"}
        filtered = {key: value for key, value in self.items() if key not in callbacks}
        return filtered == other


class FakeSamplePlayer:
    def __init__(self):
        self.calls = []

    def play_midi_note(self, midi_number, **kwargs):
        self.calls.append(("single", midi_number, PlaybackOptions(kwargs)))

    def play_midi_notes(self, midi_numbers, **kwargs):
        self.calls.append(("multiple", list(midi_numbers), PlaybackOptions(kwargs)))

    def play_melodic_interval(
        self,
        first_note,
        second_note,
        **kwargs,
    ):
        self.calls.append(("melodic", first_note, second_note, PlaybackOptions(kwargs)))

    def play_midi_sequence(self, midi_numbers, **kwargs):
        self.calls.append(("sequence", list(midi_numbers), PlaybackOptions(kwargs)))


def _complete_latest_playback(sample_player):
    """Invoke the completion callback captured by the fake audio player."""

    sample_player.calls[-1][-1]["on_complete"]()


def _submit_after_playback(session, sample_player, answer):
    """Complete the current question audio before submitting its test answer."""

    if session.is_playback_pending:
        _complete_latest_playback(sample_player)
    elif not session.is_playback_ready:
        session.play_question()
        _complete_latest_playback(sample_player)
    return session.submit_answer(answer)


def test_session_initializes_with_player_progress(session_context):
    session = session_context["session"]

    assert session.current_level == EarTrainingLevel.FOUNDATIONS
    assert session.unlocked_level == 1
    assert session.current_question is not None
    assert session.replay_count == 0
    assert session.is_answered is False

    assert ExerciseType.SINGLE_NOTE in session.available_exercises
    assert ExerciseType.MELODIC_INTERVAL in session.available_exercises
    assert ExerciseType.CHORD_QUALITY in session.available_exercises


def test_select_exercise_generates_matching_question(session_context):
    session = session_context["session"]

    question = session.select_exercise(ExerciseType.MELODIC_INTERVAL)

    assert question.exercise_type == ExerciseType.MELODIC_INTERVAL
    assert session.selected_exercise == ExerciseType.MELODIC_INTERVAL
    assert session.replay_count == 0
    assert session.is_answered is False


@pytest.mark.parametrize(
    "exercise_type",
    [
        ExerciseType.SINGLE_NOTE,
        ExerciseType.MELODIC_INTERVAL,
    ],
)
def test_foundations_introductory_exercises_start_with_four_options(
    session_context,
    exercise_type,
):
    session = session_context["session"]

    question = session.select_exercise(exercise_type)

    assert len(question.answer_options) == 4
    assert question.target_answer in question.answer_options


@pytest.mark.parametrize(
    "exercise_type, full_option_count",
    [
        (ExerciseType.SINGLE_NOTE, 12),
        (ExerciseType.MELODIC_INTERVAL, 8),
    ],
)
def test_foundations_exercise_transitions_after_25_attempts(
    session_context,
    exercise_type,
    full_option_count,
):
    session = session_context["session"]
    db = session_context["db"]
    player_id = session_context["app_state"].active_player_id

    for _ in range(24):
        db.log_ear_training_attempt(
            level=1,
            exercise_type=exercise_type.value,
            target_answer="C",
            submitted_answer="C",
            is_correct=True,
            response_time_sec=1.0,
            replay_count=0,
            player_id=player_id,
        )

    question = session.select_exercise(exercise_type)
    assert len(question.answer_options) == 4

    db.log_ear_training_attempt(
        level=1,
        exercise_type=exercise_type.value,
        target_answer="C",
        submitted_answer="C",
        is_correct=True,
        response_time_sec=1.0,
        replay_count=0,
        player_id=player_id,
    )

    question = session.new_question()

    assert len(question.answer_options) == full_option_count
    assert question.target_answer in question.answer_options


def test_foundations_attempts_are_tracked_independently_by_exercise(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    player_id = session_context["app_state"].active_player_id

    for _ in range(25):
        db.log_ear_training_attempt(
            level=1,
            exercise_type=ExerciseType.SINGLE_NOTE.value,
            target_answer="C",
            submitted_answer="C",
            is_correct=True,
            response_time_sec=1.0,
            replay_count=0,
            player_id=player_id,
        )

    question = session.select_exercise(ExerciseType.MELODIC_INTERVAL)

    assert len(question.answer_options) == 4


def test_foundations_introductory_attempts_are_player_specific(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    first_player_id = app_state.active_player_id

    for _ in range(25):
        db.log_ear_training_attempt(
            level=1,
            exercise_type=ExerciseType.SINGLE_NOTE.value,
            target_answer="C",
            submitted_answer="C",
            is_correct=True,
            response_time_sec=1.0,
            replay_count=0,
            player_id=first_player_id,
        )

    second_player_id = db.create_player("Second Player")
    assert app_state.switch_player(second_player_id) is True

    question = session.select_exercise(ExerciseType.SINGLE_NOTE)

    assert len(question.answer_options) == 4


def test_foundations_chord_quality_remains_at_four_options(
    session_context,
):
    session = session_context["session"]

    question = session.select_exercise(ExerciseType.CHORD_QUALITY)

    assert len(question.answer_options) == 4
    assert question.target_answer in question.answer_options


def test_higher_levels_keep_full_interval_options(
    session_context,
):
    session = session_context["session"]

    session.select_level(EarTrainingLevel.INTERMEDIATE)

    question = session.select_exercise(ExerciseType.MELODIC_INTERVAL)

    assert len(question.answer_options) > 4
    assert question.target_answer in question.answer_options


def test_automatic_question_playback_starts_timer_on_completion(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]

    session.select_exercise(ExerciseType.SINGLE_NOTE)
    session.play_question()

    callback = sample_player.calls[-1][2]["on_complete"]

    assert callable(callback)
    assert session._question_started_at is None
    assert session.replay_count == 0

    callback()

    assert session._question_started_at is not None
    assert session.replay_count == 0


def test_answer_is_rejected_until_playback_completes(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    question = session.current_question

    with pytest.raises(RuntimeError, match="Listen to the question audio"):
        session.submit_answer(question.target_answer)

    session.play_question()

    assert session.is_playback_pending is True
    assert session.is_playback_ready is False
    with pytest.raises(RuntimeError, match="Wait for the question audio"):
        session.submit_answer(question.target_answer)

    _complete_latest_playback(sample_player)

    assert session.is_playback_pending is False
    assert session.is_playback_ready is True
    assert session.submit_answer(question.target_answer).is_correct is True


def test_playback_failure_allows_retry_without_starting_timer(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    session.play_question()

    failed = sample_player.calls[-1][-1]["on_error"]
    failed(RuntimeError("Output device unavailable"))

    assert session.is_playback_pending is False
    assert session.is_playback_ready is False
    assert session.playback_error == "Output device unavailable"
    assert session._question_started_at is None

    with pytest.raises(RuntimeError, match="Listen to the question audio"):
        session.submit_answer(session.current_question.target_answer)

    session.replay()
    _complete_latest_playback(sample_player)

    assert session.is_playback_ready is True
    assert session.playback_error is None
    assert session._question_started_at is not None


def test_replay_restarts_answer_timing_after_audio_completes(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]

    session.play_question()
    _complete_latest_playback(sample_player)
    first_start = session._question_started_at
    assert first_start is not None

    session.replay()

    assert session.is_playback_pending is True
    assert session.is_playback_ready is False
    assert session._question_started_at is None

    _complete_latest_playback(sample_player)

    assert session.is_playback_pending is False
    assert session.is_playback_ready is True
    assert session._question_started_at is not None


def test_stale_playback_error_does_not_change_new_question(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    session.play_question()
    stale_error = sample_player.calls[-1][-1]["on_error"]

    session.new_question()
    stale_error(RuntimeError("Old playback failed"))

    assert session.playback_error is None
    assert session.is_playback_pending is False
    assert session.is_playback_ready is False


@pytest.mark.parametrize(
    "level, exercise",
    [
        (EarTrainingLevel.FOUNDATIONS, ExerciseType.SINGLE_NOTE),
        (EarTrainingLevel.FOUNDATIONS, ExerciseType.MELODIC_INTERVAL),
        (EarTrainingLevel.FOUNDATIONS, ExerciseType.CHORD_QUALITY),
        (EarTrainingLevel.INTERMEDIATE, ExerciseType.HARMONIC_INTERVAL),
        (EarTrainingLevel.INTERMEDIATE, ExerciseType.CHORD_ARPEGGIO),
        (EarTrainingLevel.ADVANCED, ExerciseType.NOTE_IDENTIFICATION),
        (EarTrainingLevel.ADVANCED, ExerciseType.INTERVAL_IDENTIFICATION),
        (EarTrainingLevel.ADVANCED, ExerciseType.CHORD_IDENTIFICATION),
        (EarTrainingLevel.ADVANCED, ExerciseType.CHORD_INVERSION),
        (EarTrainingLevel.ADVANCED, ExerciseType.COMPOUND_INTERVAL),
    ],
)
def test_every_exercise_playback_path_has_completion_and_error_callbacks(
    session_context,
    level,
    exercise,
):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    session.select_level(level)
    session.select_exercise(exercise)

    session.play_question()

    callbacks = sample_player.calls[-1][-1]
    assert callable(callbacks["on_complete"])
    assert callable(callbacks["on_error"])
    assert session.is_playback_pending is True

    callbacks["on_complete"]()
    assert session.is_playback_ready is True
    assert session.is_playback_pending is False


def test_stale_playback_completion_does_not_start_new_question_timer(
    session_context,
):
    session = session_context["session"]
    sample_player = session_context["sample_player"]

    session.select_exercise(ExerciseType.SINGLE_NOTE)
    session.play_question()
    stale_callback = sample_player.calls[-1][2]["on_complete"]

    session.new_question()
    stale_callback()

    assert session._question_started_at is None


def test_replay_uses_melodic_interval_playback(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]

    question = session.select_exercise(ExerciseType.MELODIC_INTERVAL)

    session.replay()

    assert len(sample_player.calls) == 1

    call = sample_player.calls[0]

    assert call[0] == "melodic"
    assert call[1] == question.midi_notes[0]
    assert call[2] == question.midi_notes[1]
    assert session.replay_count == 1


def test_replay_uses_single_note_playback(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]

    question = session.select_exercise(ExerciseType.SINGLE_NOTE)

    session.replay()

    assert sample_player.calls == [
        ("single", question.midi_notes[0], {"duration_sec": 1.2})
    ]
    assert session.replay_count == 1


def test_replay_uses_single_note_playback_for_note_identification(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    db.update_ear_training_progress(
        current_level=3,
        unlocked_level=3,
        player_id=app_state.active_player_id,
    )

    session.current_level = EarTrainingLevel.ADVANCED
    session.unlocked_level = 3

    session.select_level(EarTrainingLevel.ADVANCED)

    question = session.select_exercise(ExerciseType.NOTE_IDENTIFICATION)

    session.replay()

    assert sample_player.calls == [
        ("single", question.midi_notes[0], {"duration_sec": 1.2})
    ]
    assert session.replay_count == 1


def test_replay_uses_melodic_playback_for_interval_identification(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    db.update_ear_training_progress(
        current_level=3,
        unlocked_level=3,
        player_id=app_state.active_player_id,
    )

    session.current_level = EarTrainingLevel.ADVANCED
    session.unlocked_level = 3

    session.select_level(EarTrainingLevel.ADVANCED)

    question = session.select_exercise(ExerciseType.COMPOUND_INTERVAL)

    session.replay()

    assert sample_player.calls == [
        (
            "melodic",
            question.midi_notes[0],
            question.midi_notes[1],
            {
                "duration_sec": 0.65,
                "gap_sec": 0.25,
            },
        )
    ]
    assert session.replay_count == 1


def test_replay_uses_melodic_playback_for_compound_interval(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    db.update_ear_training_progress(
        current_level=3,
        unlocked_level=3,
        player_id=app_state.active_player_id,
    )

    session.current_level = EarTrainingLevel.ADVANCED
    session.unlocked_level = 3

    session.select_level(EarTrainingLevel.ADVANCED)

    question = session.select_exercise(ExerciseType.COMPOUND_INTERVAL)

    session.replay()

    assert sample_player.calls == [
        (
            "melodic",
            question.midi_notes[0],
            question.midi_notes[1],
            {
                "duration_sec": 0.65,
                "gap_sec": 0.25,
            },
        )
    ]
    assert session.replay_count == 1


def test_replay_uses_chord_playback_for_chord_identification(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    db.update_ear_training_progress(
        current_level=3,
        unlocked_level=3,
        player_id=app_state.active_player_id,
    )

    session.current_level = EarTrainingLevel.ADVANCED
    session.unlocked_level = 3

    session.select_level(EarTrainingLevel.ADVANCED)

    question = session.select_exercise(ExerciseType.CHORD_IDENTIFICATION)

    session.replay()

    assert sample_player.calls == [
        (
            "multiple",
            list(question.midi_notes),
            {"duration_sec": 1.5},
        )
    ]
    assert session.replay_count == 1


def test_replay_uses_chord_playback_for_chord_inversion(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    db.update_ear_training_progress(
        current_level=3,
        unlocked_level=3,
        player_id=app_state.active_player_id,
    )

    session.current_level = EarTrainingLevel.ADVANCED
    session.unlocked_level = 3

    session.select_level(EarTrainingLevel.ADVANCED)

    question = session.select_exercise(ExerciseType.CHORD_INVERSION)

    session.replay()

    assert sample_player.calls == [
        (
            "multiple",
            list(question.midi_notes),
            {"duration_sec": 1.5},
        )
    ]
    assert session.replay_count == 1


def test_replay_uses_sequential_playback_for_chord_arpeggios(
    session_context,
):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    session.select_level(EarTrainingLevel.INTERMEDIATE)
    question = session.select_exercise(ExerciseType.CHORD_ARPEGGIO)
    session.replay()

    assert sample_player.calls == [
        (
            "sequence",
            list(question.midi_notes),
            {"note_duration_sec": 0.32, "gap_sec": 0.06},
        )
    ]
    assert session.replay_count == 1


def test_correct_answer_is_recorded(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    question = session.current_question

    result = _submit_after_playback(session, sample_player, question.target_answer)

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=10,
    )

    assert result.is_correct is True
    assert result.correct_answer == question.target_answer
    assert result.submitted_answer == question.target_answer
    assert result.xp_earned >= 0
    assert result.response_time_sec >= 0.1

    assert len(attempts) == 1
    assert attempts[0]["is_correct"] is True
    assert attempts[0]["target_answer"] == question.target_answer
    assert session.is_answered is True


def test_failed_answer_recording_leaves_question_retryable(
    session_context,
    monkeypatch,
):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    question = session.current_question

    original_profile = app_state.user_profile
    original_record = db.record_ear_training_attempt

    def fail_recording(**kwargs):
        raise RuntimeError("Simulated persistence failure")

    monkeypatch.setattr(db, "record_ear_training_attempt", fail_recording)

    with pytest.raises(RuntimeError, match="Simulated persistence failure"):
        _submit_after_playback(session, sample_player, question.target_answer)

    assert session.is_answered is False
    assert app_state.user_profile is original_profile

    with db._get_connection() as conn:
        practice_count = conn.execute(
            "SELECT COUNT(*) FROM practice_attempts"
        ).fetchone()[0]
        ear_count = conn.execute(
            "SELECT COUNT(*) FROM ear_training_attempts"
        ).fetchone()[0]

    assert practice_count == 0
    assert ear_count == 0

    monkeypatch.setattr(db, "record_ear_training_attempt", original_record)

    result = _submit_after_playback(session, sample_player, question.target_answer)

    assert result.is_correct is True
    assert session.is_answered is True
    assert app_state.user_profile.total_xp == result.xp_earned

    with db._get_connection() as conn:
        practice_count = conn.execute(
            "SELECT COUNT(*) FROM practice_attempts"
        ).fetchone()[0]
        ear_count = conn.execute(
            "SELECT COUNT(*) FROM ear_training_attempts"
        ).fetchone()[0]

    assert practice_count == 1
    assert ear_count == 1


def test_incorrect_answer_is_recorded(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    question = session.current_question

    incorrect_answer = "__incorrect_answer__"

    result = _submit_after_playback(session, sample_player, incorrect_answer)

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=10,
    )

    assert result.is_correct is False
    assert len(attempts) == 1
    assert attempts[0]["is_correct"] is False
    assert attempts[0]["submitted_answer"] == incorrect_answer


def test_replay_count_is_saved_with_attempt(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    session.replay()
    _complete_latest_playback(sample_player)
    session.replay()

    question = session.current_question
    result = _submit_after_playback(session, sample_player, question.target_answer)

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=1,
    )

    assert result.replay_count == 2
    assert attempts[0]["replay_count"] == 2


def test_duplicate_answer_submission_is_rejected(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    question = session.current_question

    _submit_after_playback(session, sample_player, question.target_answer)

    with pytest.raises(RuntimeError, match="already been answered"):
        _submit_after_playback(session, sample_player, question.target_answer)

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=10,
    )

    assert len(attempts) == 1


# All levels remain available during beta testing.


@pytest.mark.parametrize(
    "level",
    [
        EarTrainingLevel.FOUNDATIONS,
        EarTrainingLevel.INTERMEDIATE,
        EarTrainingLevel.ADVANCED,
        EarTrainingLevel.ACTIVE_RECALL,
    ],
)
def test_all_curriculum_levels_are_selectable(
    session_context,
    level,
):
    session = session_context["session"]

    question = session.select_level(level)

    assert session.current_level == level
    assert question.level == level
    assert session.unlocked_level == 1


def test_unavailable_exercise_cannot_be_selected(session_context):
    session = session_context["session"]

    with pytest.raises(ValueError, match="not available"):
        session.select_exercise(ExerciseType.HARMONIC_INTERVAL)


@pytest.mark.parametrize(
    ("previous_correct", "expected_unlocked"),
    [
        (14, 1),
        (15, 2),
    ],
)
def test_progression_uses_80_percent_threshold(
    session_context,
    previous_correct,
    expected_unlocked,
):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    player_id = app_state.active_player_id

    for index in range(19):
        db.log_ear_training_attempt(
            level=1,
            exercise_type="single_note",
            target_answer="C",
            submitted_answer="C" if index < previous_correct else "D",
            is_correct=index < previous_correct,
            response_time_sec=1.0,
            replay_count=0,
            player_id=player_id,
        )

    question = session.current_question

    # The twentieth attempt completes the progress check.
    _submit_after_playback(session, sample_player, question.target_answer)

    progress = db.get_ear_training_progress(player_id=player_id)

    assert session.unlocked_level == expected_unlocked
    assert progress["unlocked_level"] == expected_unlocked


def test_active_recall_level_can_be_selected(session_context):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    db.update_ear_training_progress(
        current_level=4,
        unlocked_level=4,
        player_id=app_state.active_player_id,
    )

    session.unlocked_level = 4

    question = session.select_level(EarTrainingLevel.ACTIVE_RECALL)

    assert question.level == EarTrainingLevel.ACTIVE_RECALL
    assert question.answer_options == ()
    assert session.current_level == EarTrainingLevel.ACTIVE_RECALL


def test_active_recall_correct_answer_is_recorded(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    db.update_ear_training_progress(
        current_level=4,
        unlocked_level=4,
        player_id=app_state.active_player_id,
    )

    session.unlocked_level = 4
    session.select_level(EarTrainingLevel.ACTIVE_RECALL)

    question = session.select_exercise(ExerciseType.NOTE_IDENTIFICATION)

    answer = question.target_answer
    result = _submit_after_playback(session, sample_player, answer)

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=1,
    )

    assert result.is_correct is True
    assert result.submitted_answer == answer
    assert attempts[0]["is_correct"] is True
    assert attempts[0]["level"] == 4
    assert session.is_answered is True


def test_active_recall_incorrect_answer_is_recorded(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    db.update_ear_training_progress(
        current_level=4,
        unlocked_level=4,
        player_id=app_state.active_player_id,
    )

    session.unlocked_level = 4
    session.select_level(EarTrainingLevel.ACTIVE_RECALL)

    session.select_exercise(ExerciseType.NOTE_IDENTIFICATION)

    result = _submit_after_playback(session, sample_player, "Incorrect Answer")

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=1,
    )

    assert result.is_correct is False
    assert attempts[0]["is_correct"] is False
    assert attempts[0]["level"] == 4


def test_active_recall_replay_count_is_recorded(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    db.update_ear_training_progress(
        current_level=4,
        unlocked_level=4,
        player_id=app_state.active_player_id,
    )

    session.unlocked_level = 4
    session.select_level(EarTrainingLevel.ACTIVE_RECALL)

    question = session.select_exercise(ExerciseType.NOTE_IDENTIFICATION)

    session.replay()
    _complete_latest_playback(sample_player)
    session.replay()

    _submit_after_playback(session, sample_player, question.target_answer)

    attempts = db.get_ear_training_attempts(
        player_id=app_state.active_player_id,
        limit=1,
    )

    assert attempts[0]["replay_count"] == 2


def test_active_recall_does_not_unlock_another_level(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    db.update_ear_training_progress(
        current_level=4,
        unlocked_level=4,
        player_id=app_state.active_player_id,
    )

    session.unlocked_level = 4
    session.select_level(EarTrainingLevel.ACTIVE_RECALL)

    for _ in range(20):
        question = session.current_question
        _submit_after_playback(session, sample_player, question.target_answer)
        session.new_question()

    assert session.unlocked_level == 4

    progress = db.get_ear_training_progress(player_id=app_state.active_player_id)

    assert progress["unlocked_level"] == 4


def test_player_switch_invalidates_previous_question(session_context):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]

    old_player_id = app_state.active_player_id
    old_question = session.current_question

    new_player_id = db.create_player("Second Player")

    assert app_state.switch_player(new_player_id) is True

    with pytest.raises(
        RuntimeError,
        match="active player changed",
    ):
        session.submit_answer(old_question.target_answer)

    assert session._loaded_player_id == new_player_id
    assert session.current_question is not None
    assert session.current_question != old_question
    assert session.selected_exercise is None

    old_player_attempts = db.get_ear_training_attempts(
        player_id=old_player_id,
    )
    new_player_attempts = db.get_ear_training_attempts(
        player_id=new_player_id,
    )

    assert old_player_attempts == []
    assert new_player_attempts == []


def test_player_switch_blocks_replay_of_previous_question(session_context):
    session = session_context["session"]
    db = session_context["db"]
    app_state = session_context["app_state"]
    sample_player = session_context["sample_player"]

    new_player_id = db.create_player("Second Player")
    app_state.switch_player(new_player_id)

    with pytest.raises(
        RuntimeError,
        match="active player changed",
    ):
        session.replay()

    assert sample_player.calls == []
    assert session._loaded_player_id == new_player_id



def test_cancel_playback_invalidates_queued_question_callbacks(session_context):
    session = session_context["session"]
    sample_player = session_context["sample_player"]
    notifications = []
    session.on_playback_state_change = lambda: notifications.append(True)

    session.play_question()
    assert session.is_playback_pending is True
    completion = sample_player.calls[-1][-1]["on_complete"]
    notifications.clear()

    session.cancel_playback()
    completion()

    assert session.is_playback_pending is False
    assert session.is_playback_ready is False
    assert session.playback_error is None
    assert notifications == []
