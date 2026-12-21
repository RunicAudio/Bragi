# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
import math
import sqlite3

import pytest

from storage.db_manager import DatabaseManager


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Create an isolated database for each test."""
    db_file = tmp_path / "test_practice_repository.db"
    monkeypatch.setattr(
        "storage.db_manager.get_db_path",
        lambda: db_file,
    )
    return DatabaseManager()


def _log_valid_attempt(db, **overrides):
    values = {
        "view_mode": "TRAINER",
        "trainer_submode": "SINGLE_NOTE",
        "target_name": "C#4",
        "response_time_sec": 1.25,
        "is_correct": True,
        "xp_earned": 25,
    }
    values.update(overrides)
    db.log_attempt(**values)


@pytest.mark.parametrize(
    "field,value",
    [
        ("view_mode", ""),
        ("view_mode", "   "),
        ("trainer_submode", ""),
        ("trainer_submode", "   "),
        ("target_name", ""),
        ("target_name", "   "),
    ],
)
def test_log_attempt_rejects_empty_text_fields(db, field, value):
    with pytest.raises(ValueError, match="cannot be empty"):
        _log_valid_attempt(db, **{field: value})

    assert db.get_analytics_summary()["total_attempts"] == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("view_mode", None),
        ("view_mode", 1),
        ("trainer_submode", None),
        ("trainer_submode", True),
        ("target_name", None),
        ("target_name", 1.5),
    ],
)
def test_log_attempt_rejects_non_string_text_fields(db, field, value):
    with pytest.raises(TypeError, match="must be a string"):
        _log_valid_attempt(db, **{field: value})

    assert db.get_analytics_summary()["total_attempts"] == 0


@pytest.mark.parametrize(
    "response_time",
    [float("nan"), float("inf"), float("-inf"), -0.01],
)
def test_log_attempt_rejects_invalid_response_times(db, response_time):
    with pytest.raises(ValueError, match="finite and non-negative"):
        _log_valid_attempt(db, response_time_sec=response_time)

    assert db.get_analytics_summary()["total_attempts"] == 0


@pytest.mark.parametrize("response_time", [None, "1.0", True])
def test_log_attempt_rejects_non_numeric_response_times(db, response_time):
    with pytest.raises(TypeError, match="must be a number"):
        _log_valid_attempt(db, response_time_sec=response_time)

    assert db.get_analytics_summary()["total_attempts"] == 0


@pytest.mark.parametrize("is_correct", [0, 1, "true", None])
def test_log_attempt_rejects_non_boolean_correctness(db, is_correct):
    with pytest.raises(TypeError, match="must be a boolean"):
        _log_valid_attempt(db, is_correct=is_correct)

    assert db.get_analytics_summary()["total_attempts"] == 0


@pytest.mark.parametrize("xp_earned", [-1])
def test_log_attempt_rejects_negative_xp(db, xp_earned):
    with pytest.raises(ValueError, match="cannot be negative"):
        _log_valid_attempt(db, xp_earned=xp_earned)

    assert db.get_analytics_summary()["total_attempts"] == 0


@pytest.mark.parametrize("xp_earned", [1.5, "25", True, None])
def test_log_attempt_rejects_non_integer_xp(db, xp_earned):
    with pytest.raises(TypeError, match="must be an integer"):
        _log_valid_attempt(db, xp_earned=xp_earned)

    assert db.get_analytics_summary()["total_attempts"] == 0


def test_log_attempt_accepts_zero_values_and_preserves_text(db):
    _log_valid_attempt(
        db,
        view_mode="ear_training",
        trainer_submode="SINGLE_NOTE",
        target_name="  C#4  ",
        response_time_sec=0,
        is_correct=False,
        xp_earned=0,
    )

    with db._get_connection() as conn:
        row = conn.execute(
            "SELECT view_mode, trainer_submode, target_name, "
            "response_time_sec, is_correct, xp_earned "
            "FROM practice_attempts"
        ).fetchone()

    assert tuple(row) == (
        "ear_training",
        "SINGLE_NOTE",
        "  C#4  ",
        0.0,
        0,
        0,
    )


def test_log_attempt_accepts_case_variants_and_player_scope(db):
    second_player = db.create_player("Alex")

    _log_valid_attempt(
        db,
        view_mode="trainer",
        trainer_submode="single_note",
        target_name="F#",
        player_id=second_player,
    )

    assert db.get_analytics_summary(second_player)["total_attempts"] == 1
    assert db.get_analytics_summary(1)["total_attempts"] == 0
