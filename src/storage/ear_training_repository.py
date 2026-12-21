# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Persist Ear Training progress and attempts in SQLite."""

from datetime import datetime, timezone
import math
import time
from typing import Any, Dict, List, Optional


class EarTrainingRepository:
    """Handle persistence of Ear Training progress and attempts."""

    def __init__(self, db_manager) -> None:
        self._db_manager = db_manager

    def create_default_progress(
        self,
        conn,
        player_id: int,
    ) -> None:
        """Create initial Ear Training progress in the caller's transaction."""
        conn.execute(
            """
            INSERT INTO ear_training_progress (
                player_id,
                current_level,
                unlocked_level,
                updated_at
            )
            VALUES (?, 1, 1, ?)
            """,
            (player_id, datetime.now(timezone.utc).isoformat()),
        )

    def reset_player_progress_records(self, conn, player_id: int) -> None:
        """Reset Ear Training progress and history in the caller's transaction."""
        conn.execute(
            "DELETE FROM ear_training_attempts WHERE player_id = ?",
            (player_id,),
        )
        conn.execute(
            """
            UPDATE ear_training_progress
            SET current_level = 1,
                unlocked_level = 1,
                updated_at = ?
            WHERE player_id = ?
            """,
            (datetime.now(timezone.utc).isoformat(), player_id),
        )


    def get_ear_training_progress(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, int]:
        with self._db_manager._get_connection() as conn:
            player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            row = conn.execute(
                """
                SELECT current_level, unlocked_level
                FROM ear_training_progress
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchone()

            if row is None:
                raise ValueError("Ear Training progress not found.")

            return {
                "current_level": row["current_level"],
                "unlocked_level": row["unlocked_level"],
            }

    def update_ear_training_progress(
        self,
        current_level: int,
        unlocked_level: int,
        player_id: Optional[int] = None,
    ) -> None:
        for name, value in (
            ("current_level", current_level),
            ("unlocked_level", unlocked_level),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 1 <= value <= 4
            ):
                raise ValueError(
                    f"{name} must be an integer between 1 and 4."
                )

        with self._db_manager._get_connection() as conn:
            player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            row = conn.execute(
                """
                SELECT unlocked_level
                FROM ear_training_progress
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchone()

            if row is None:
                raise ValueError("Ear Training progress not found.")

            effective_unlocked = max(
                row["unlocked_level"],
                unlocked_level,
            )
            # Commented out til finished with Beta testing
            # if current_level > effective_unlocked:
            #     raise ValueError(
            #         "Cannot select a locked Ear Training level."
            #     )

            conn.execute(
                """
                UPDATE ear_training_progress
                SET current_level = ?,
                    unlocked_level = ?,
                    updated_at = ?
                WHERE player_id = ?
                """,
                (
                    current_level,
                    effective_unlocked,
                    datetime.now(timezone.utc).isoformat(),
                    player_id,
                ),
            )


    def log_ear_training_attempt(
        self,
        level: int,
        exercise_type: str,
        target_answer: str,
        submitted_answer: str,
        is_correct: bool,
        response_time_sec: float,
        replay_count: int,
        player_id: Optional[int] = None,
    ) -> None:
        with self._db_manager._get_connection() as conn:
            resolved_player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            self.log_ear_training_attempt_in_connection(
                conn,
                level,
                exercise_type,
                target_answer,
                submitted_answer,
                is_correct,
                response_time_sec,
                replay_count,
                resolved_player_id,
            )

    def log_ear_training_attempt_in_connection(
        self,
        conn,
        level: int,
        exercise_type: str,
        target_answer: str,
        submitted_answer: str,
        is_correct: bool,
        response_time_sec: float,
        replay_count: int,
        player_id: int,
    ) -> None:
        """Insert a validated Ear Training attempt in the caller's transaction."""
        if isinstance(level, bool) or not isinstance(level, int) or not 1 <= level <= 4:
            raise ValueError("Level must be an integer between 1 and 4.")

        if not isinstance(exercise_type, str) or not exercise_type.strip():
            raise ValueError("Exercise type cannot be empty.")

        if not isinstance(target_answer, str) or not target_answer.strip():
            raise ValueError("Target answer cannot be empty.")

        if not isinstance(submitted_answer, str):
            raise ValueError("Submitted answer must be a string.")

        if not isinstance(is_correct, bool):
            raise ValueError("is_correct must be a boolean.")

        if (
            isinstance(response_time_sec, bool)
            or not isinstance(response_time_sec, (int, float))
        ):
            raise ValueError("Response time must be a finite, non-negative number.")

        try:
            response_time_is_finite = math.isfinite(response_time_sec)
        except OverflowError:
            response_time_is_finite = False

        if not response_time_is_finite or response_time_sec < 0:
            raise ValueError("Response time must be a finite, non-negative number.")

        if (
            isinstance(replay_count, bool)
            or not isinstance(replay_count, int)
            or replay_count < 0
        ):
            raise ValueError("Replay count must be a non-negative integer.")

        conn.execute(
            """
            INSERT INTO ear_training_attempts (
                player_id,
                timestamp,
                level,
                exercise_type,
                target_answer,
                submitted_answer,
                is_correct,
                response_time_sec,
                replay_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                player_id,
                time.time(),
                level,
                exercise_type.strip(),
                target_answer.strip(),
                submitted_answer.strip(),
                1 if is_correct else 0,
                float(response_time_sec),
                replay_count,
            ),
        )

    def get_ear_training_attempts(
        self,
        player_id: Optional[int] = None,
        limit: Optional[int] = None,
        level: Optional[int] = None,
        exercise_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if limit is not None:
            if (
                isinstance(limit, bool)
                or not isinstance(limit, int)
                or limit < 1
            ):
                raise ValueError("Limit must be a positive integer.")

        if level is not None:
            if (
                isinstance(level, bool)
                or not isinstance(level, int)
                or not 1 <= level <= 4
            ):
                raise ValueError("Level must be an integer between 1 and 4.")

        if exercise_type is not None:
            if not isinstance(exercise_type, str) or not exercise_type.strip():
                raise ValueError("Exercise type cannot be empty.")

        with self._db_manager._get_connection() as conn:
            player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            query = """
                SELECT
                    id,
                    timestamp,
                    level,
                    exercise_type,
                    target_answer,
                    submitted_answer,
                    is_correct,
                    response_time_sec,
                    replay_count
                FROM ear_training_attempts
                WHERE player_id = ?
            """

            parameters: tuple = (player_id,)

            if level is not None:
                query += " AND level = ?"
                parameters += (level,)

            if exercise_type is not None:
                query += " AND exercise_type = ?"
                parameters += (exercise_type,)

            query += " ORDER BY timestamp DESC, id DESC"

            if limit is not None:
                query += " LIMIT ?"
                parameters += (limit,)

            rows = conn.execute(query, parameters).fetchall()

            return [
                {
                    "id": row["id"],
                    "timestamp": row["timestamp"],
                    "level": row["level"],
                    "exercise_type": row["exercise_type"],
                    "target_answer": row["target_answer"],
                    "submitted_answer": row["submitted_answer"],
                    "is_correct": bool(row["is_correct"]),
                    "response_time_sec": row["response_time_sec"],
                    "replay_count": row["replay_count"],
                }
                for row in rows
            ]
