# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Persist Vocal Trainer progression, assessments, and scored exercise attempts."""

from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from domain import vocal_progression
from domain.vocal_progression import VocalAssessmentResult
from domain.vocal_training import VocalExerciseType, VocalistLevel, get_curriculum

if TYPE_CHECKING:
    from domain.vocal_scoring import VocalExerciseScore


class VocalTrainingRepository:
    """Store player-scoped Vocal Trainer progress and immutable result history."""

    def __init__(self, db_manager) -> None:
        self._db_manager = db_manager

    @staticmethod
    def _validate_level(level: VocalistLevel, name: str = "level") -> None:
        if not isinstance(level, VocalistLevel):
            raise TypeError(f"{name} must be a VocalistLevel")

    @staticmethod
    def _validate_timestamp(value: float, name: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a finite timestamp.")
        try:
            valid = math.isfinite(value)
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError(f"{name} must be a finite timestamp.")
        return float(value)

    def create_default_progress(self, conn, player_id: int) -> None:
        """Create initial Freshman progress within the caller's transaction."""
        conn.execute(
            """
            INSERT INTO vocal_training_progress (
                player_id, current_level, unlocked_level, updated_at
            )
            VALUES (?, 1, 1, ?)
            """,
            (player_id, datetime.now(timezone.utc).isoformat()),
        )

    def reset_player_progress_records(self, conn, player_id: int) -> None:
        """Delete vocal history and restore Freshman progression atomically."""
        conn.execute(
            "DELETE FROM vocal_exercise_attempts WHERE player_id = ?",
            (player_id,),
        )
        conn.execute(
            "DELETE FROM vocal_assessments WHERE player_id = ?",
            (player_id,),
        )
        conn.execute(
            """
            UPDATE vocal_training_progress
            SET current_level = 1, unlocked_level = 1, updated_at = ?
            WHERE player_id = ?
            """,
            (datetime.now(timezone.utc).isoformat(), player_id),
        )

    def get_progress(self, player_id: int | None = None) -> dict[str, int]:
        with self._db_manager._get_connection() as conn:
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            row = conn.execute(
                """
                SELECT current_level, unlocked_level
                FROM vocal_training_progress WHERE player_id = ?
                """,
                (resolved,),
            ).fetchone()
            if row is None:
                raise ValueError("Vocal Training progress not found.")
            return {
                "current_level": row["current_level"],
                "unlocked_level": row["unlocked_level"],
            }

    def set_current_level(
        self, level: VocalistLevel, player_id: int | None = None
    ) -> None:
        self._validate_level(level)
        with self._db_manager._get_connection() as conn:
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            row = conn.execute(
                """
                SELECT unlocked_level FROM vocal_training_progress
                WHERE player_id = ?
                """,
                (resolved,),
            ).fetchone()
            if row is None:
                raise ValueError("Vocal Training progress not found.")
            if (
                not vocal_progression.TESTING_ACCESS_ENABLED
                and int(level) > row["unlocked_level"]
            ):
                raise ValueError("Cannot select a locked Vocal Trainer level.")
            conn.execute(
                """
                UPDATE vocal_training_progress
                SET current_level = ?, updated_at = ?
                WHERE player_id = ?
                """,
                (int(level), datetime.now(timezone.utc).isoformat(), resolved),
            )

    def record_exercise_attempt(
        self,
        level: VocalistLevel,
        score: VocalExerciseScore,
        target_midi_notes: tuple[int, ...],
        target_duration_seconds: float,
        started_at: float,
        completed_at: float,
        player_id: int | None = None,
    ) -> int:
        """Persist a completed scored attempt and return its database ID."""
        self._validate_level(level)
        score_fields = (
            "exercise_type",
            "overall_score",
            "pitch_accuracy_score",
            "duration_coverage_score",
            "stability_score",
            "completion_score",
            "note_scores",
            "voiced_frame_count",
            "total_frame_count",
        )
        if any(not hasattr(score, field) for field in score_fields):
            raise TypeError("score must provide the VocalExerciseScore fields.")
        if not isinstance(score.exercise_type, VocalExerciseType):
            raise TypeError("score.exercise_type must be a VocalExerciseType.")
        if score.exercise_type not in get_curriculum(level).required_exercises:
            raise ValueError(
                "Exercise is not required by the supplied Vocal Trainer level."
            )
        if (
            not isinstance(target_midi_notes, tuple)
            or not target_midi_notes
            or any(
                isinstance(note, bool)
                or not isinstance(note, int)
                or not 0 <= note <= 127
                for note in target_midi_notes
            )
        ):
            raise ValueError(
                "target_midi_notes must be a tuple of MIDI notes from 0 to 127."
            )
        duration = self._validate_timestamp(
            target_duration_seconds, "target_duration_seconds"
        )
        if duration <= 0:
            raise ValueError("target_duration_seconds must be positive.")
        started = self._validate_timestamp(started_at, "started_at")
        completed = self._validate_timestamp(completed_at, "completed_at")
        if completed < started:
            raise ValueError("completed_at cannot precede started_at.")

        if not isinstance(score.note_scores, tuple):
            raise ValueError("note_scores must be a tuple.")
        percentages = (
            score.overall_score,
            score.pitch_accuracy_score,
            score.duration_coverage_score,
            score.stability_score,
            score.completion_score,
            *score.note_scores,
        )
        try:
            invalid_percentage = any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0.0 <= value <= 100.0
                for value in percentages
            )
        except OverflowError:
            invalid_percentage = True
        if invalid_percentage:
            raise ValueError(
                "Score components must be finite percentages from 0 to 100."
            )
        for name, value in (
            ("voiced_frame_count", score.voiced_frame_count),
            ("total_frame_count", score.total_frame_count),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer.")
        if score.voiced_frame_count > score.total_frame_count:
            raise ValueError("voiced_frame_count cannot exceed total_frame_count.")

        with self._db_manager._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            progress = conn.execute(
                """
                SELECT unlocked_level FROM vocal_training_progress
                WHERE player_id = ?
                """,
                (resolved,),
            ).fetchone()
            if progress is None:
                raise ValueError("Vocal Training progress not found.")
            if (
                not vocal_progression.TESTING_ACCESS_ENABLED
                and int(level) > progress["unlocked_level"]
            ):
                raise ValueError(
                    "Cannot record an attempt for a locked Vocal Trainer level."
                )
            cursor = conn.execute(
                """
                INSERT INTO vocal_exercise_attempts (
                    player_id, timestamp, level, exercise_type,
                    target_midi_notes_json, target_duration_seconds,
                    started_at, completed_at, overall_score,
                    pitch_accuracy_score, duration_coverage_score,
                    stability_score, completion_score, note_scores_json,
                    voiced_frame_count, total_frame_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resolved,
                    time.time(),
                    int(level),
                    score.exercise_type.value,
                    json.dumps(target_midi_notes),
                    duration,
                    started,
                    completed,
                    float(score.overall_score),
                    float(score.pitch_accuracy_score),
                    float(score.duration_coverage_score),
                    float(score.stability_score),
                    float(score.completion_score),
                    json.dumps(score.note_scores),
                    score.voiced_frame_count,
                    score.total_frame_count,
                ),
            )
            return int(cursor.lastrowid)

    def get_exercise_attempts(
        self,
        player_id: int | None = None,
        level: VocalistLevel | None = None,
        exercise_type: VocalExerciseType | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        if level is not None:
            self._validate_level(level)
        if exercise_type is not None and not isinstance(
            exercise_type, VocalExerciseType
        ):
            raise TypeError("exercise_type must be a VocalExerciseType")
        if limit is not None and (
            isinstance(limit, bool) or not isinstance(limit, int) or limit < 1
        ):
            raise ValueError("limit must be a positive integer.")
        with self._db_manager._get_connection() as conn:
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            query = """
                SELECT id, timestamp, level, exercise_type,
                    target_midi_notes_json, target_duration_seconds,
                    started_at, completed_at, overall_score,
                    pitch_accuracy_score, duration_coverage_score,
                    stability_score, completion_score, note_scores_json,
                    voiced_frame_count, total_frame_count
                FROM vocal_exercise_attempts WHERE player_id = ?
            """
            parameters: tuple[Any, ...] = (resolved,)
            if level is not None:
                query += " AND level = ?"
                parameters += (int(level),)
            if exercise_type is not None:
                query += " AND exercise_type = ?"
                parameters += (exercise_type.value,)
            query += " ORDER BY timestamp DESC, id DESC"
            if limit is not None:
                query += " LIMIT ?"
                parameters += (limit,)
            rows = conn.execute(query, parameters).fetchall()
            return [
                {
                    "id": row["id"],
                    "timestamp": row["timestamp"],
                    "level": VocalistLevel(row["level"]),
                    "exercise_type": VocalExerciseType(row["exercise_type"]),
                    "target_midi_notes": tuple(
                        json.loads(row["target_midi_notes_json"])
                    ),
                    "target_duration_seconds": row["target_duration_seconds"],
                    "started_at": row["started_at"],
                    "completed_at": row["completed_at"],
                    "overall_score": row["overall_score"],
                    "pitch_accuracy_score": row["pitch_accuracy_score"],
                    "duration_coverage_score": row["duration_coverage_score"],
                    "stability_score": row["stability_score"],
                    "completion_score": row["completion_score"],
                    "note_scores": tuple(json.loads(row["note_scores_json"])),
                    "voiced_frame_count": row["voiced_frame_count"],
                    "total_frame_count": row["total_frame_count"],
                }
                for row in rows
            ]

    def get_best_exercise_scores(
        self, level: VocalistLevel, player_id: int | None = None
    ) -> dict[VocalExerciseType, float]:
        """Return best scores for one player and one vocalist level."""
        self._validate_level(level)
        with self._db_manager._get_connection() as conn:
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            rows = conn.execute(
                """
                SELECT exercise_type, MAX(overall_score) AS best_score
                FROM vocal_exercise_attempts
                WHERE player_id = ? AND level = ?
                GROUP BY exercise_type
                """,
                (resolved, int(level)),
            ).fetchall()
            return {
                VocalExerciseType(row["exercise_type"]): float(row["best_score"])
                for row in rows
            }

    def record_assessment(
        self,
        result: VocalAssessmentResult,
        player_id: int | None = None,
    ) -> int:
        """Save an assessment and its monotonic unlock update in one transaction."""
        if not isinstance(result, VocalAssessmentResult):
            raise TypeError("result must be a VocalAssessmentResult")
        self._validate_level(result.level)
        self._validate_level(result.unlocked_level, "unlocked_level")
        try:
            valid_score = (
                not isinstance(result.overall_score, bool)
                and isinstance(result.overall_score, (int, float))
                and math.isfinite(result.overall_score)
                and 0.0 <= result.overall_score <= 100.0
            )
        except OverflowError:
            valid_score = False
        if not valid_score:
            raise ValueError(
                "Assessment score must be a finite percentage from 0 to 100."
            )
        if not isinstance(result.passed, bool):
            raise ValueError("passed must be a boolean.")
        if not isinstance(result.missing_exercises, tuple) or any(
            not isinstance(item, VocalExerciseType) for item in result.missing_exercises
        ):
            raise TypeError(
                "missing_exercises must be a tuple of VocalExerciseType values."
            )
        required = get_curriculum(result.level).required_exercises
        if len(set(result.missing_exercises)) != len(result.missing_exercises) or any(
            item not in required for item in result.missing_exercises
        ):
            raise ValueError(
                "missing_exercises must contain unique required exercises."
            )
        expected_pass = not result.missing_exercises and result.overall_score >= 80.0
        if result.passed != expected_pass:
            raise ValueError(
                "Assessment pass status does not match its score and completion."
            )

        with self._db_manager._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            progress = conn.execute(
                """
                SELECT unlocked_level FROM vocal_training_progress
                WHERE player_id = ?
                """,
                (resolved,),
            ).fetchone()
            if progress is None:
                raise ValueError("Vocal Training progress not found.")
            if vocal_progression.TESTING_ACCESS_ENABLED:
                # Testing access must not permanently unlock levels in saved progress.
                expected_unlock = progress["unlocked_level"]
            else:
                if int(result.level) > progress["unlocked_level"]:
                    raise ValueError("Cannot assess a locked Vocal Trainer level.")
                expected_unlock = progress["unlocked_level"]
                if result.passed and result.level < VocalistLevel.SENIOR:
                    expected_unlock = max(expected_unlock, int(result.level) + 1)
                if int(result.unlocked_level) != expected_unlock:
                    raise ValueError(
                        "Assessment unlock result does not match saved progression."
                    )
            cursor = conn.execute(
                """
                INSERT INTO vocal_assessments (
                    player_id, timestamp, level, overall_score,
                    passed, missing_exercises_json, unlocked_level
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resolved,
                    time.time(),
                    int(result.level),
                    float(result.overall_score),
                    1 if result.passed else 0,
                    json.dumps([item.value for item in result.missing_exercises]),
                    expected_unlock,
                ),
            )
            conn.execute(
                """
                UPDATE vocal_training_progress
                SET unlocked_level = ?, updated_at = ?
                WHERE player_id = ?
                """,
                (
                    expected_unlock,
                    datetime.now(timezone.utc).isoformat(),
                    resolved,
                ),
            )
            return int(cursor.lastrowid)

    def get_assessments(
        self,
        player_id: int | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        if limit is not None and (
            isinstance(limit, bool) or not isinstance(limit, int) or limit < 1
        ):
            raise ValueError("limit must be a positive integer.")
        with self._db_manager._get_connection() as conn:
            resolved = self._db_manager._resolve_player_id_in_connection(
                conn, player_id
            )
            query = """
                SELECT id, timestamp, level, overall_score, passed,
                    missing_exercises_json, unlocked_level
                FROM vocal_assessments WHERE player_id = ?
                ORDER BY timestamp DESC, id DESC
            """
            parameters: tuple[Any, ...] = (resolved,)
            if limit is not None:
                query += " LIMIT ?"
                parameters += (limit,)
            return [
                {
                    "id": row["id"],
                    "timestamp": row["timestamp"],
                    "level": VocalistLevel(row["level"]),
                    "overall_score": row["overall_score"],
                    "passed": bool(row["passed"]),
                    "missing_exercises": tuple(
                        VocalExerciseType(item)
                        for item in json.loads(row["missing_exercises_json"])
                    ),
                    "unlocked_level": VocalistLevel(row["unlocked_level"]),
                }
                for row in conn.execute(query, parameters).fetchall()
            ]
