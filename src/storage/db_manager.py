# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Save player profiles, instrument settings, practice history, and progress in SQLite."""
from domain.instrument_definitions import InstrumentConfiguration

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Set

from storage.path_utils import get_db_path
from storage.db_migrations import DatabaseMigrations
from storage.player_repository import (
    HeroBossData,
    PlayerData,
    PlayerRepository,
    UserProfileData,
)
from storage.instrument_repository import InstrumentRepository
from storage.practice_repository import PracticeRepository
from storage.ear_training_repository import EarTrainingRepository


class DatabaseManager:
    """Thread-safe SQLite DAO managing persistent application state."""

    _instance: Optional["DatabaseManager"] = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self.db_path = get_db_path()
        self._migrations = DatabaseMigrations()
        self._players = PlayerRepository(self)
        self._instruments = InstrumentRepository(self)
        self._practice = PracticeRepository(self)
        self._ear_training = EarTrainingRepository(self)
        self._init_db()

    @classmethod
    def get_instance(cls) -> "DatabaseManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    # Set up the database and update older database versions.

    def _init_db(self) -> None:
        """Initialize the database and apply pending migrations atomically."""
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            version = conn.execute("PRAGMA user_version").fetchone()[0]

            if version < 1:
                self._migrations._migrate_to_multi_player(conn)

            if version < 2:
                self._migrations._migrate_to_instrument_configurations(conn)

            if version < 3:
                self._migrations._migrate_to_ear_training(conn)

            self._migrations._create_missing_rows(conn)

            conn.execute("PRAGMA user_version = 3")
            conn.commit()
    def _get_player_repository(self) -> PlayerRepository:
        """Return the player repository, initializing it for legacy instances."""
        repository = self.__dict__.get("_players")
        if repository is None:
            repository = PlayerRepository(self)
            self._players = repository
        return repository

    def _get_instrument_repository(self) -> InstrumentRepository:
        """Return the instrument repository, initializing it for legacy instances."""
        repository = self.__dict__.get("_instruments")
        if repository is None:
            repository = InstrumentRepository(self)
            self._instruments = repository
        return repository

    def _get_practice_repository(self) -> PracticeRepository:
        """Return the practice repository, initializing it for legacy instances."""
        repository = self.__dict__.get("_practice")
        if repository is None:
            repository = PracticeRepository(self)
            self._practice = repository
        return repository

    def _get_ear_training_repository(self) -> EarTrainingRepository:
        """Return the Ear Training repository, initializing it for legacy instances."""
        repository = self.__dict__.get("_ear_training")
        if repository is None:
            repository = EarTrainingRepository(self)
            self._ear_training = repository
        return repository

    # Player, application-setting, and player-progress operations.
    def get_players(self) -> List[PlayerData]:
        return self._get_player_repository().get_players()

    def get_player(self, player_id: int) -> Optional[PlayerData]:
        return self._get_player_repository().get_player(player_id)

    def create_player(self, name: str) -> int:
        return self._get_player_repository().create_player(name)

    def get_active_player_id(self) -> int:
        return self._get_player_repository().get_active_player_id()

    def set_active_player_id(self, player_id: int) -> None:
        return self._get_player_repository().set_active_player_id(player_id)

    def get_setting(
        self,
        key: str,
        default: Optional[str] = None,
    ) -> Optional[str]:
        return self._get_player_repository().get_setting(key, default)

    def set_setting(self, key: str, value: str) -> None:
        return self._get_player_repository().set_setting(key, value)

    def rename_player(self, player_id: int, name: str) -> None:
        return self._get_player_repository().rename_player(player_id, name)

    def delete_player(self, player_id: int) -> int:
        return self._get_player_repository().delete_player(player_id)

    def _resolve_player_id(self, player_id: Optional[int]) -> int:
        return self._get_player_repository()._resolve_player_id(player_id)

    def get_user_profile(
        self,
        player_id: Optional[int] = None,
    ) -> UserProfileData:
        return self._get_player_repository().get_user_profile(player_id)

    def update_user_profile(
        self,
        total_xp: int,
        user_level: int,
        current_streak: int,
        last_practice_date: str,
        player_id: Optional[int] = None,
    ) -> None:
        return self._get_player_repository().update_user_profile(
            total_xp,
            user_level,
            current_streak,
            last_practice_date,
            player_id,
        )

    def get_unlocked_badge_ids(
        self,
        player_id: Optional[int] = None,
    ) -> Set[str]:
        return self._get_player_repository().get_unlocked_badge_ids(player_id)

    def unlock_badge(
        self,
        badge_id: str,
        player_id: Optional[int] = None,
    ) -> bool:
        return self._get_player_repository().unlock_badge(badge_id, player_id)

    def get_hero_boss_progress(
        self,
        player_id: Optional[int] = None,
    ) -> HeroBossData:
        return self._get_player_repository().get_hero_boss_progress(player_id)

    def update_hero_boss_progress(
        self,
        notes: int,
        chords: int,
        arpeggios: int,
        player_id: Optional[int] = None,
    ) -> None:
        return self._get_player_repository().update_hero_boss_progress(
            notes,
            chords,
            arpeggios,
            player_id,
        )

    # Save instrument and tuning settings.

    def get_instrument_configuration(
        self,
        player_id: Optional[int] = None,
    ) -> InstrumentConfiguration:
        return self._get_instrument_repository().get_instrument_configuration(
            player_id
        )

    def save_instrument_configuration(
        self,
        configuration: InstrumentConfiguration,
        player_id: Optional[int] = None,
    ) -> None:
        return self._get_instrument_repository().save_instrument_configuration(
            configuration,
            player_id,
        )

    # Record trainer practice attempts.

    def log_attempt(
        self,
        view_mode: str,
        trainer_submode: str,
        target_name: str,
        response_time_sec: float,
        is_correct: bool,
        xp_earned: int,
        player_id: Optional[int] = None,
    ) -> None:
        return self._get_practice_repository().log_attempt(
            view_mode,
            trainer_submode,
            target_name,
            response_time_sec,
            is_correct,
            xp_earned,
            player_id,
        )

    def get_analytics_summary(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Return player-scoped practice totals and actionable performance breakdowns."""
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            summary = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COALESCE(SUM(is_correct), 0) AS correct,
                    AVG(response_time_sec) AS avg_speed
                FROM practice_attempts
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchone()

            targets = conn.execute(
                """
                SELECT
                    target_name,
                    COUNT(*) AS attempts,
                    COALESCE(SUM(is_correct), 0) AS correct
                FROM practice_attempts
                WHERE player_id = ?
                GROUP BY target_name
                ORDER BY attempts DESC, target_name
                """,
                (player_id,),
            ).fetchall()

            views = conn.execute(
                """
                SELECT
                    UPPER(view_mode) AS view_mode,
                    COUNT(*) AS attempts,
                    COALESCE(SUM(is_correct), 0) AS correct,
                    AVG(response_time_sec) AS avg_speed
                FROM practice_attempts
                WHERE player_id = ?
                GROUP BY UPPER(view_mode)
                ORDER BY attempts DESC
                """,
                (player_id,),
            ).fetchall()

            trainer_modes = conn.execute(
                """
                SELECT
                    UPPER(trainer_submode) AS trainer_submode,
                    COUNT(*) AS attempts,
                    COALESCE(SUM(is_correct), 0) AS correct,
                    AVG(response_time_sec) AS avg_speed,
                    COALESCE(SUM(CASE
                        WHEN is_correct = 1 AND response_time_sec < 3.0
                        THEN 1 ELSE 0 END), 0) AS correct_under_3s,
                    COALESCE(SUM(CASE
                        WHEN is_correct = 1 AND response_time_sec < 2.0
                        THEN 1 ELSE 0 END), 0) AS correct_under_2s,
                    MIN(CASE WHEN is_correct = 1
                        THEN response_time_sec END) AS fastest_correct
                FROM practice_attempts
                WHERE player_id = ? AND UPPER(view_mode) = 'TRAINER'
                GROUP BY UPPER(trainer_submode)
                ORDER BY attempts DESC
                """,
                (player_id,),
            ).fetchall()

            daily_rows = conn.execute(
                """
                SELECT
                    date(timestamp, 'unixepoch', 'localtime') AS practice_date,
                    COUNT(*) AS attempts,
                    COALESCE(SUM(is_correct), 0) AS correct
                FROM practice_attempts
                WHERE player_id = ?
                  AND timestamp >= strftime('%s', 'now', '-13 days')
                GROUP BY date(timestamp, 'unixepoch')
                ORDER BY practice_date
                """,
                (player_id,),
            ).fetchall()

            recent_note_rows = conn.execute(
                """
                SELECT is_correct
                FROM practice_attempts
                WHERE player_id = ?
                  AND UPPER(view_mode) = 'TRAINER'
                  AND UPPER(trainer_submode) = 'SINGLE_NOTE'
                ORDER BY timestamp DESC, id DESC
                LIMIT 25
                """,
                (player_id,),
            ).fetchall()

            recent_trainer_note_streak = 0
            for row in recent_note_rows:
                if not row["is_correct"]:
                    break
                recent_trainer_note_streak += 1

            total = summary["total"] or 0
            correct = summary["correct"] or 0
            accuracy = correct / total * 100.0 if total else 0.0

            def build_breakdown(rows: list) -> Dict[str, Any]:
                result = {}
                for row in rows:
                    attempts = row["attempts"]
                    row_correct = row["correct"] or 0
                    result[str(row[0])] = {
                        "attempts": attempts,
                        "correct": row_correct,
                        "accuracy_percentage": round(
                            row_correct / attempts * 100.0, 1
                        ) if attempts else 0.0,
                        "avg_response_speed_sec": round(
                            row["avg_speed"] or 0.0, 2
                        ),
                    }
                return result

            trainer_breakdown = {}
            for row in trainer_modes:
                attempts = row["attempts"]
                row_correct = row["correct"] or 0
                trainer_breakdown[str(row["trainer_submode"])] = {
                    "attempts": attempts,
                    "correct": row_correct,
                    "accuracy_percentage": round(
                        row_correct / attempts * 100.0, 1
                    ) if attempts else 0.0,
                    "avg_response_speed_sec": round(
                        row["avg_speed"] or 0.0, 2
                    ),
                    "correct_under_3s": row["correct_under_3s"],
                    "correct_under_2s": row["correct_under_2s"],
                    "fastest_correct_sec": (
                        round(row["fastest_correct"], 2)
                        if row["fastest_correct"] is not None else None
                    ),
                }

            return {
                "total_attempts": total,
                "correct_attempts": correct,
                "accuracy_percentage": round(accuracy, 1),
                "avg_response_speed_sec": round(
                    summary["avg_speed"] or 0.0, 2
                ),
                "target_breakdown": {
                    row["target_name"]: {
                        "attempts": row["attempts"],
                        "correct": row["correct"] or 0,
                    }
                    for row in targets
                },
                "view_breakdown": build_breakdown(views),
                "trainer_mode_breakdown": trainer_breakdown,
                "recent_trainer_note_streak": recent_trainer_note_streak,
                "daily_activity": [
                    {
                        "date": row["practice_date"],
                        "attempts": row["attempts"],
                        "correct": row["correct"],
                    }
                    for row in daily_rows
                ],
            }

    # Save Ear Training progress and results.

    def get_ear_training_progress(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, int]:
        return self._get_ear_training_repository().get_ear_training_progress(
            player_id
        )

    def update_ear_training_progress(
        self,
        current_level: int,
        unlocked_level: int,
        player_id: Optional[int] = None,
    ) -> None:
        return self._get_ear_training_repository().update_ear_training_progress(
            current_level,
            unlocked_level,
            player_id,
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
        return self._get_ear_training_repository().log_ear_training_attempt(
            level,
            exercise_type,
            target_answer,
            submitted_answer,
            is_correct,
            response_time_sec,
            replay_count,
            player_id,
        )

    def get_ear_training_attempts(
        self,
        player_id: Optional[int] = None,
        limit: Optional[int] = None,
        level: Optional[int] = None,
        exercise_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        return self._get_ear_training_repository().get_ear_training_attempts(
            player_id,
            limit,
            level,
            exercise_type,
        )

    def get_ear_training_analytics(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            summary = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(is_correct) AS correct,
                    AVG(response_time_sec) AS avg_speed,
                    AVG(replay_count) AS avg_replays
                FROM ear_training_attempts
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchone()

            exercise_rows = conn.execute(
                """
                SELECT
                    exercise_type,
                    COUNT(*) AS attempts,
                    SUM(is_correct) AS correct
                FROM ear_training_attempts
                WHERE player_id = ?
                GROUP BY exercise_type
                """,
                (player_id,),
            ).fetchall()

            level_rows = conn.execute(
                """
                SELECT
                    level,
                    COUNT(*) AS attempts,
                    SUM(is_correct) AS correct
                FROM ear_training_attempts
                WHERE player_id = ?
                GROUP BY level
                ORDER BY level
                """,
                (player_id,),
            ).fetchall()

            answer_rows = conn.execute(
                """
                SELECT
                    exercise_type,
                    target_answer,
                    COUNT(*) AS attempts,
                    COALESCE(SUM(is_correct), 0) AS correct
                FROM ear_training_attempts
                WHERE player_id = ?
                GROUP BY exercise_type, target_answer
                """,
                (player_id,),
            ).fetchall()

            recent_rows = conn.execute(
                """
                SELECT is_correct
                FROM ear_training_attempts
                WHERE player_id = ?
                ORDER BY timestamp DESC, id DESC
                LIMIT 20
                """,
                (player_id,),
            ).fetchall()

            recent_correct_streak = 0
            for row in recent_rows:
                if not row["is_correct"]:
                    break
                recent_correct_streak += 1

            total = summary["total"] or 0
            correct = summary["correct"] or 0

            accuracy = (
                correct / total * 100.0
                if total > 0
                else 0.0
            )

            def build_breakdown(rows: list) -> Dict[str, Any]:
                return {
                    str(row[0]): {
                        "attempts": row["attempts"],
                        "correct": row["correct"] or 0,
                        "accuracy_percentage": round(
                            (row["correct"] or 0) / row["attempts"] * 100.0,
                            1,
                        ),
                    }
                    for row in rows
                }

            answer_breakdown: Dict[str, Dict[str, Any]] = {}
            for row in answer_rows:
                exercise = row["exercise_type"]
                attempts = row["attempts"]
                correct_count = row["correct"] or 0
                answer_breakdown.setdefault(exercise, {})[
                    row["target_answer"]
                ] = {
                    "attempts": attempts,
                    "correct": correct_count,
                    "accuracy_percentage": round(
                        correct_count / attempts * 100.0, 1
                    ) if attempts else 0.0,
                }

            return {
                "total_attempts": total,
                "correct_attempts": correct,
                "accuracy_percentage": round(accuracy, 1),
                "avg_response_speed_sec": round(
                    summary["avg_speed"] or 0.0, 2
                ),
                "avg_replay_count": round(
                    summary["avg_replays"] or 0.0, 2
                ),
                "exercise_breakdown": build_breakdown(exercise_rows),
                "level_breakdown": build_breakdown(level_rows),
                "answer_breakdown": answer_breakdown,
                "recent_correct_streak": recent_correct_streak,
            }

    # Save the badges each player has earned.

    def reset_player_progress(
        self,
        player_id: Optional[int] = None,
    ) -> None:
        """Reset all progress for one player without deleting the player."""

        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute(
                """
                UPDATE user_profile
                SET total_xp = 0,
                    user_level = 1,
                    current_streak = 0,
                    last_practice_date = ''
                WHERE player_id = ?
                """,
                (player_id,),
            )

            conn.execute(
                "DELETE FROM practice_attempts WHERE player_id = ?",
                (player_id,),
            )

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
                (
                    datetime.now(timezone.utc).isoformat(),
                    player_id,
                ),
            )

            conn.execute(
                "DELETE FROM unlocked_badges WHERE player_id = ?",
                (player_id,),
            )

            conn.execute(
                """
                UPDATE hero_boss_progress
                SET consecutive_notes = 0,
                    consecutive_chords = 0,
                    consecutive_arpeggios = 0
                WHERE player_id = ?
                """,
                (player_id,),
            )

            conn.commit()
