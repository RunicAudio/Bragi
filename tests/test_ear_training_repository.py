# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
import pytest

from storage.db_manager import DatabaseManager


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Create an isolated database for each test."""
    db_file = tmp_path / "test_ear_training_repository.db"
    monkeypatch.setattr(
        "storage.db_manager.get_db_path",
        lambda: db_file,
    )
    return DatabaseManager()


def _log_valid_attempt(db, **overrides):
    values = {
        "level": 1,
        "exercise_type": "single_note",
        "target_answer": "C4",
        "submitted_answer": "C4",
        "is_correct": True,
        "response_time_sec": 1.25,
        "replay_count": 0,
    }
    values.update(overrides)
    db.log_ear_training_attempt(**values)


@pytest.mark.parametrize(
    "response_time",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        -0.01,
        10**1000,
    ],
)
def test_log_ear_training_attempt_rejects_non_finite_or_negative_response_times(
    db,
    response_time,
):
    with pytest.raises(ValueError, match="finite, non-negative"):
        _log_valid_attempt(db, response_time_sec=response_time)

    assert db.get_ear_training_attempts() == []


@pytest.mark.parametrize(
    "response_time",
    [None, "1.0", True],
)
def test_log_ear_training_attempt_rejects_non_numeric_response_times(
    db,
    response_time,
):
    with pytest.raises(ValueError, match="finite, non-negative"):
        _log_valid_attempt(db, response_time_sec=response_time)

    assert db.get_ear_training_attempts() == []


@pytest.mark.parametrize(
    "response_time",
    [0, 0.0, 0.75, 12],
)
def test_log_ear_training_attempt_accepts_finite_non_negative_response_times(
    db,
    response_time,
):
    _log_valid_attempt(db, response_time_sec=response_time)

    attempts = db.get_ear_training_attempts()

    assert len(attempts) == 1
    assert attempts[0]["response_time_sec"] == float(response_time)
