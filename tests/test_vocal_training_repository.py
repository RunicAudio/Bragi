# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test player-scoped Vocal Trainer persistence and database migration."""

import sqlite3

import pytest

from domain import vocal_progression
from domain.vocal_progression import evaluate_vocal_assessment
from domain.vocal_scoring import VocalExerciseScore
from domain.vocal_training import (
    FRESHMAN_EXERCISES,
    VocalExerciseType,
    VocalistLevel,
    get_curriculum,
)
from storage.db_manager import DatabaseManager


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Create an isolated SQLite database for each test."""
    db_file = tmp_path / "test_vocal_training.db"
    monkeypatch.setattr("storage.db_manager.get_db_path", lambda: db_file)
    return DatabaseManager()


def _score(exercise_type, value=76.5):
    return VocalExerciseScore(
        exercise_type=exercise_type,
        overall_score=value,
        pitch_accuracy_score=value,
        duration_coverage_score=72.0,
        stability_score=81.0,
        completion_score=100.0,
        note_scores=(value, 80.0),
        voiced_frame_count=42,
        total_frame_count=50,
    )


def _record_attempt(
    db,
    exercise_type=VocalExerciseType.PITCH_MATCHING,
    value=76.5,
    player_id=None,
    level=VocalistLevel.FRESHMAN,
):
    return db.record_vocal_exercise_attempt(
        level=level,
        score=_score(exercise_type, value),
        target_midi_notes=(60,),
        target_duration_seconds=2.5,
        started_at=100.0,
        completed_at=102.5,
        player_id=player_id,
    )


def test_vocal_progress_starts_at_freshman_for_every_player(db):
    assert db.get_vocal_training_progress(1) == {
        "current_level": 1,
        "unlocked_level": 1,
    }

    second_player = db.create_player("Second Player")
    assert db.get_vocal_training_progress(second_player) == {
        "current_level": 1,
        "unlocked_level": 1,
    }


def test_vocal_progress_and_attempts_are_player_scoped(db):
    second_player = db.create_player("Second Player")
    _record_attempt(db, value=91.0, player_id=1)

    assert db.get_vocal_best_scores(level=VocalistLevel.FRESHMAN, player_id=1) == {
        VocalExerciseType.PITCH_MATCHING: 91.0
    }
    assert (
        db.get_vocal_best_scores(level=VocalistLevel.FRESHMAN, player_id=second_player)
        == {}
    )


def test_best_scores_are_isolated_by_vocalist_level(db):
    _record_attempt(db, value=91.0)
    db.record_vocal_assessment(
        evaluate_vocal_assessment(
            VocalistLevel.FRESHMAN,
            {exercise: 80.0 for exercise in FRESHMAN_EXERCISES},
        )
    )
    _record_attempt(
        db,
        exercise_type=VocalExerciseType.INTERVAL_SINGING,
        value=96.0,
        level=VocalistLevel.SOPHOMORE,
    )

    assert db.get_vocal_best_scores(level=VocalistLevel.FRESHMAN) == {
        VocalExerciseType.PITCH_MATCHING: 91.0
    }
    assert db.get_vocal_best_scores(level=VocalistLevel.SOPHOMORE) == {
        VocalExerciseType.INTERVAL_SINGING: 96.0
    }


def test_exercise_attempt_persists_full_score_breakdown(db):
    attempt_id = _record_attempt(db)
    attempts = db.get_vocal_exercise_attempts()

    assert len(attempts) == 1
    attempt = attempts[0]
    assert attempt["id"] == attempt_id
    assert attempt["level"] == VocalistLevel.FRESHMAN
    assert attempt["exercise_type"] == VocalExerciseType.PITCH_MATCHING
    assert attempt["target_midi_notes"] == (60,)
    assert attempt["target_duration_seconds"] == 2.5
    assert attempt["started_at"] == 100.0
    assert attempt["completed_at"] == 102.5
    assert attempt["overall_score"] == 76.5
    assert attempt["pitch_accuracy_score"] == 76.5
    assert attempt["duration_coverage_score"] == 72.0
    assert attempt["stability_score"] == 81.0
    assert attempt["completion_score"] == 100.0
    assert attempt["note_scores"] == (76.5, 80.0)
    assert attempt["voiced_frame_count"] == 42
    assert attempt["total_frame_count"] == 50


def test_best_score_keeps_highest_attempt_not_latest_attempt(db):
    _record_attempt(db, value=91.0)
    _record_attempt(db, value=14.9)
    _record_attempt(db, value=82.0)

    assert (
        db.get_vocal_best_scores(level=VocalistLevel.FRESHMAN)[
            VocalExerciseType.PITCH_MATCHING
        ]
        == 91.0
    )
    attempts = db.get_vocal_exercise_attempts()
    assert [item["overall_score"] for item in attempts] == [82.0, 14.9, 91.0]


def test_attempt_history_supports_level_exercise_and_limit_filters(db):
    _record_attempt(db, VocalExerciseType.PITCH_MATCHING, 90.0)
    _record_attempt(db, VocalExerciseType.SUSTAINED_NOTE, 85.0)
    _record_attempt(db, VocalExerciseType.SCALE_SINGING, 80.0)

    attempts = db.get_vocal_exercise_attempts(
        level=VocalistLevel.FRESHMAN,
        exercise_type=VocalExerciseType.SUSTAINED_NOTE,
        limit=1,
    )
    assert len(attempts) == 1
    assert attempts[0]["exercise_type"] == VocalExerciseType.SUSTAINED_NOTE


def test_locked_level_attempts_are_rejected(db, monkeypatch):
    monkeypatch.setattr(vocal_progression, "TESTING_ACCESS_ENABLED", False)
    with pytest.raises(ValueError, match="locked"):
        db.record_vocal_exercise_attempt(
            level=VocalistLevel.SOPHOMORE,
            score=_score(VocalExerciseType.INTERVAL_SINGING),
            target_midi_notes=(60, 64),
            target_duration_seconds=2.0,
            started_at=10.0,
            completed_at=12.0,
        )

    assert db.get_vocal_exercise_attempts() == []


def test_testing_access_allows_selecting_locked_level_without_changing_unlock(db):
    db.set_vocal_training_level(VocalistLevel.SENIOR)

    assert db.get_vocal_training_progress() == {
        "current_level": 4,
        "unlocked_level": 1,
    }


def test_testing_access_allows_recording_locked_level_attempt(db):
    attempt_id = _record_attempt(
        db,
        exercise_type=VocalExerciseType.INTERVAL_SINGING,
        level=VocalistLevel.SOPHOMORE,
    )

    attempts = db.get_vocal_exercise_attempts(level=VocalistLevel.SOPHOMORE)
    assert len(attempts) == 1
    assert attempts[0]["id"] == attempt_id


def test_assessment_history_saves_failed_result_without_unlocking(db):
    scores = {exercise: 14.9 for exercise in FRESHMAN_EXERCISES}
    result = evaluate_vocal_assessment(VocalistLevel.FRESHMAN, scores)

    assessment_id = db.record_vocal_assessment(result)
    saved = db.get_vocal_assessments()

    assert len(saved) == 1
    assert saved[0]["id"] == assessment_id
    assert saved[0]["overall_score"] == pytest.approx(14.9)
    assert saved[0]["passed"] is False
    assert saved[0]["missing_exercises"] == ()
    assert saved[0]["unlocked_level"] == VocalistLevel.FRESHMAN
    assert db.get_vocal_training_progress()["unlocked_level"] == 1


def test_passing_assessment_unlocks_sophomore_and_persists(db, monkeypatch):
    monkeypatch.setattr(vocal_progression, "TESTING_ACCESS_ENABLED", False)
    scores = {exercise: 80.0 for exercise in FRESHMAN_EXERCISES}
    result = evaluate_vocal_assessment(VocalistLevel.FRESHMAN, scores)

    db.record_vocal_assessment(result)

    assert db.get_vocal_training_progress() == {
        "current_level": 1,
        "unlocked_level": 2,
    }
    assert db.get_vocal_assessments()[0]["passed"] is True
    db.set_vocal_training_level(VocalistLevel.SOPHOMORE)
    assert db.get_vocal_training_progress()["current_level"] == 2


def test_vocal_progress_and_scores_survive_database_reinitialization(
    db, monkeypatch
):
    monkeypatch.setattr(vocal_progression, "TESTING_ACCESS_ENABLED", False)
    _record_attempt(db, value=88.0)
    db.record_vocal_assessment(
        evaluate_vocal_assessment(
            VocalistLevel.FRESHMAN,
            {exercise: 84.0 for exercise in FRESHMAN_EXERCISES},
        )
    )
    db.set_vocal_training_level(VocalistLevel.SOPHOMORE)

    reopened = DatabaseManager()

    assert reopened.get_vocal_training_progress() == {
        "current_level": 2,
        "unlocked_level": 2,
    }
    assert reopened.get_vocal_best_scores(level=VocalistLevel.FRESHMAN) == {
        VocalExerciseType.PITCH_MATCHING: 88.0
    }
    assert reopened.get_vocal_assessments()[0]["passed"] is True


def test_testing_access_records_higher_level_assessment_without_persisting_unlock(
    db,
):
    result = evaluate_vocal_assessment(
        VocalistLevel.SENIOR,
        {
            exercise: 90.0
            for exercise in get_curriculum(VocalistLevel.SENIOR).required_exercises
        },
        unlocked_level=VocalistLevel.SENIOR,
    )

    db.record_vocal_assessment(result)

    saved = db.get_vocal_assessments()[0]
    assert saved["level"] == VocalistLevel.SENIOR
    assert saved["passed"] is True
    assert saved["unlocked_level"] == VocalistLevel.FRESHMAN
    assert db.get_vocal_training_progress()["unlocked_level"] == 1


def test_incomplete_assessment_is_recorded_as_failed(db):
    result = evaluate_vocal_assessment(
        VocalistLevel.FRESHMAN,
        {FRESHMAN_EXERCISES[0]: 100.0},
    )
    db.record_vocal_assessment(result)

    saved = db.get_vocal_assessments()[0]
    assert saved["passed"] is False
    assert saved["missing_exercises"] == FRESHMAN_EXERCISES[1:]
    assert db.get_vocal_training_progress()["unlocked_level"] == 1


def test_vocal_progress_cannot_select_locked_level_or_relock_earned_levels(
    db, monkeypatch
):
    monkeypatch.setattr(vocal_progression, "TESTING_ACCESS_ENABLED", False)
    with pytest.raises(ValueError, match="locked"):
        db.set_vocal_training_level(VocalistLevel.SOPHOMORE)

    db.record_vocal_assessment(
        evaluate_vocal_assessment(
            VocalistLevel.FRESHMAN,
            {exercise: 85.0 for exercise in FRESHMAN_EXERCISES},
        )
    )
    db.set_vocal_training_level(VocalistLevel.SOPHOMORE)

    assert db.get_vocal_training_progress() == {
        "current_level": 2,
        "unlocked_level": 2,
    }


def test_reset_player_progress_clears_vocal_history_and_unlocks(db):
    player_id = db.create_player("Second Player")
    db.record_vocal_assessment(
        evaluate_vocal_assessment(
            VocalistLevel.FRESHMAN,
            {exercise: 90.0 for exercise in FRESHMAN_EXERCISES},
        ),
        player_id=player_id,
    )
    db.record_vocal_exercise_attempt(
        VocalistLevel.FRESHMAN,
        _score(VocalExerciseType.PITCH_MATCHING, 90.0),
        (60,),
        2.0,
        1.0,
        3.0,
        player_id=player_id,
    )

    db.reset_player_progress(player_id)

    assert db.get_vocal_training_progress(player_id) == {
        "current_level": 1,
        "unlocked_level": 1,
    }
    assert db.get_vocal_exercise_attempts(player_id) == []
    assert db.get_vocal_assessments(player_id) == []
    assert db.get_vocal_training_progress(1)["unlocked_level"] == 1


def test_vocal_tables_migrate_existing_version_three_database(db):
    with db._get_connection() as conn:
        conn.execute("DROP TABLE vocal_assessments")
        conn.execute("DROP TABLE vocal_exercise_attempts")
        conn.execute("DROP TABLE vocal_training_progress")
        conn.execute("PRAGMA user_version = 3")

    migrated = DatabaseManager()

    assert migrated.get_vocal_training_progress(1) == {
        "current_level": 1,
        "unlocked_level": 1,
    }
    with migrated._get_connection() as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 4


@pytest.mark.parametrize(
    "started_at,completed_at",
    [(float("nan"), 2.0), (1.0, float("inf")), (3.0, 2.0)],
)
def test_invalid_attempt_timestamps_are_rejected(db, started_at, completed_at):
    with pytest.raises(ValueError):
        db.record_vocal_exercise_attempt(
            VocalistLevel.FRESHMAN,
            _score(VocalExerciseType.PITCH_MATCHING),
            (60,),
            2.0,
            started_at,
            completed_at,
        )
    assert db.get_vocal_exercise_attempts() == []


def test_failed_assessment_write_rolls_back_without_unlocking(db):
    with db._get_connection() as conn:
        conn.execute(
            """
            CREATE TRIGGER fail_vocal_progress_update
            BEFORE UPDATE ON vocal_training_progress
            BEGIN
                SELECT RAISE(ABORT, 'simulated progression write failure');
            END
            """
        )

    result = evaluate_vocal_assessment(
        VocalistLevel.FRESHMAN,
        {exercise: 80.0 for exercise in FRESHMAN_EXERCISES},
    )
    with pytest.raises(
        sqlite3.IntegrityError, match="simulated progression write failure"
    ):
        db.record_vocal_assessment(result)

    assert db.get_vocal_assessments() == []
    assert db.get_vocal_training_progress()["unlocked_level"] == 1
