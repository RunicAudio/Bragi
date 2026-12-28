# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Save player profiles, instrument settings, practice history, and progress in SQLite."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Optional

from domain.instrument_definitions import InstrumentConfiguration
from domain.vocal_progression import VocalAssessmentResult
from domain.vocal_training import VocalExerciseType, VocalistLevel
from storage.analytics_repository import AnalyticsRepository
from storage.db_migrations import DatabaseMigrations
from storage.ear_training_repository import EarTrainingRepository
from storage.instrument_repository import InstrumentRepository
from storage.path_utils import get_db_path
from storage.player_repository import (
    HeroBossData,
    PlayerData,
    PlayerRepository,
    UserProfileData,
)
from storage.practice_repository import PracticeRepository
from storage.vocal_training_repository import VocalTrainingRepository

if TYPE_CHECKING:
    from domain.vocal_scoring import VocalExerciseScore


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
        self._analytics = AnalyticsRepository(self)
        self._vocal_training = VocalTrainingRepository(self)
        self._init_db()

    @classmethod
    def get_instance(cls) -> "DatabaseManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @contextmanager
    def _get_connection(self) -> Iterator[sqlite3.Connection]:
        """Provide a configured connection and always close it after use."""
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)

        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")

            yield conn
            conn.commit()
        except BaseException:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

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

            if version < 4:
                self._migrations._migrate_to_vocal_training(conn)

            self._migrations._create_missing_rows(conn)

            conn.execute("PRAGMA user_version = 4")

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

    def _get_vocal_training_repository(self) -> VocalTrainingRepository:
        """Return the Vocal Trainer repository, initializing legacy instances."""
        repository = self.__dict__.get("_vocal_training")
        if repository is None:
            repository = VocalTrainingRepository(self)
            self._vocal_training = repository
        return repository

    def _get_analytics_repository(self) -> AnalyticsRepository:
        """Return the analytics repository, initializing it for legacy instances."""
        repository = self.__dict__.get("_analytics")
        if repository is None:
            repository = AnalyticsRepository(self)
            self._analytics = repository
        return repository

    # Player, application-setting, and player-progress operations.
    def get_players(self) -> list[PlayerData]:
        return self._get_player_repository().get_players()

    def get_player(self, player_id: int) -> PlayerData | None:
        return self._get_player_repository().get_player(player_id)

    def create_player(self, name: str) -> int:
        """Create a player and all initial records in one transaction."""
        name = name.strip()
        if not name:
            raise ValueError("Player name cannot be empty.")

        players = self._get_player_repository()
        instruments = self._get_instrument_repository()
        ear_training = self._get_ear_training_repository()
        vocal_training = self._get_vocal_training_repository()

        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            player_id = players.create_player_record(conn, name)
            players.create_initial_progress_records(conn, player_id)
            ear_training.create_default_progress(conn, player_id)
            vocal_training.create_default_progress(conn, player_id)
            instruments.create_default_configuration(conn, player_id)
            players.set_active_player_id_in_connection(conn, player_id)

        return player_id

    def get_active_player_id(self) -> int:
        return self._get_player_repository().get_active_player_id()

    def set_active_player_id(self, player_id: int) -> None:
        return self._get_player_repository().set_active_player_id(player_id)

    def get_setting(
        self,
        key: str,
        default: str | None = None,
    ) -> str | None:
        return self._get_player_repository().get_setting(key, default)

    def set_setting(self, key: str, value: str) -> None:
        return self._get_player_repository().set_setting(key, value)

    def rename_player(self, player_id: int, name: str) -> None:
        return self._get_player_repository().rename_player(player_id, name)

    def delete_player(self, player_id: int) -> int:
        return self._get_player_repository().delete_player(player_id)

    def _resolve_player_id(self, player_id: int | None) -> int:
        return self._get_player_repository()._resolve_player_id(player_id)

    def _resolve_player_id_in_connection(
        self,
        conn: sqlite3.Connection,
        player_id: int | None,
    ) -> int:
        """Resolve a player without opening a second connection."""
        return self._get_player_repository()._resolve_player_id_in_connection(
            conn,
            player_id,
        )

    def get_user_profile(
        self,
        player_id: int | None = None,
    ) -> UserProfileData:
        return self._get_player_repository().get_user_profile(player_id)

    def update_user_profile(
        self,
        total_xp: int,
        user_level: int,
        current_streak: int,
        last_practice_date: str,
        player_id: int | None = None,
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
        player_id: int | None = None,
    ) -> set[str]:
        return self._get_player_repository().get_unlocked_badge_ids(player_id)

    def unlock_badge(
        self,
        badge_id: str,
        player_id: int | None = None,
    ) -> bool:
        return self._get_player_repository().unlock_badge(badge_id, player_id)

    def get_hero_boss_progress(
        self,
        player_id: int | None = None,
    ) -> HeroBossData:
        return self._get_player_repository().get_hero_boss_progress(player_id)

    def update_hero_boss_progress(
        self,
        notes: int,
        chords: int,
        arpeggios: int,
        player_id: int | None = None,
    ) -> None:
        return self._get_player_repository().update_hero_boss_progress(
            notes,
            chords,
            arpeggios,
            player_id,
        )

    def record_practice_attempt(
        self,
        total_xp: int,
        user_level: int,
        current_streak: int,
        last_practice_date: str,
        view_mode: str,
        trainer_submode: str,
        target_name: str,
        response_time_sec: float,
        is_correct: bool,
        xp_earned: int,
        player_id: int | None = None,
        hero_boss: HeroBossData | None = None,
    ) -> None:
        """Persist a trainer result and its progress changes atomically."""
        players = self._get_player_repository()
        practice = self._get_practice_repository()

        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            resolved_player_id = self._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            players.update_user_profile_in_connection(
                conn,
                total_xp,
                user_level,
                current_streak,
                last_practice_date,
                resolved_player_id,
            )
            practice.log_attempt_in_connection(
                conn,
                view_mode,
                trainer_submode,
                target_name,
                response_time_sec,
                is_correct,
                xp_earned,
                resolved_player_id,
            )
            if hero_boss is not None:
                players.update_hero_boss_progress_in_connection(
                    conn,
                    hero_boss.consecutive_notes,
                    hero_boss.consecutive_chords,
                    hero_boss.consecutive_arpeggios,
                    resolved_player_id,
                )

    def record_ear_training_attempt(
        self,
        total_xp: int,
        user_level: int,
        current_streak: int,
        last_practice_date: str,
        view_mode: str,
        trainer_submode: str,
        target_name: str,
        response_time_sec: float,
        is_correct: bool,
        xp_earned: int,
        level: int,
        exercise_type: str,
        target_answer: str,
        submitted_answer: str,
        replay_count: int,
        player_id: int | None = None,
    ) -> None:
        """Persist an Ear Training result and its progress changes atomically."""
        players = self._get_player_repository()
        practice = self._get_practice_repository()
        ear_training = self._get_ear_training_repository()

        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            resolved_player_id = self._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            players.update_user_profile_in_connection(
                conn,
                total_xp,
                user_level,
                current_streak,
                last_practice_date,
                resolved_player_id,
            )
            practice.log_attempt_in_connection(
                conn,
                view_mode,
                trainer_submode,
                target_name,
                response_time_sec,
                is_correct,
                xp_earned,
                resolved_player_id,
            )
            ear_training.log_ear_training_attempt_in_connection(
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

    # Save instrument and tuning settings.

    def get_instrument_configuration(
        self,
        player_id: int | None = None,
    ) -> InstrumentConfiguration:
        return self._get_instrument_repository().get_instrument_configuration(player_id)

    def save_instrument_configuration(
        self,
        configuration: InstrumentConfiguration,
        player_id: int | None = None,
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
        player_id: int | None = None,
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
        player_id: int | None = None,
    ) -> dict[str, Any]:
        return self._get_analytics_repository().get_analytics_summary(player_id)

    # Save Ear Training progress and results.

    def get_ear_training_progress(
        self,
        player_id: int | None = None,
    ) -> dict[str, int]:
        return self._get_ear_training_repository().get_ear_training_progress(player_id)

    def update_ear_training_progress(
        self,
        current_level: int,
        unlocked_level: int,
        player_id: int | None = None,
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
        player_id: int | None = None,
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
        player_id: int | None = None,
        limit: int | None = None,
        level: int | None = None,
        exercise_type: str | None = None,
    ) -> list[dict[str, Any]]:
        return self._get_ear_training_repository().get_ear_training_attempts(
            player_id,
            limit,
            level,
            exercise_type,
        )

    def get_ear_training_analytics(
        self,
        player_id: int | None = None,
    ) -> dict[str, Any]:
        return self._get_analytics_repository().get_ear_training_analytics(player_id)

    # Save Vocal Trainer progression, assessments, and exercise history.

    def get_vocal_training_progress(
        self, player_id: int | None = None
    ) -> dict[str, int]:
        return self._get_vocal_training_repository().get_progress(player_id)

    def set_vocal_training_level(
        self, level: VocalistLevel, player_id: int | None = None
    ) -> None:
        return self._get_vocal_training_repository().set_current_level(level, player_id)

    def record_vocal_exercise_attempt(
        self,
        level: VocalistLevel,
        score: VocalExerciseScore,
        target_midi_notes: tuple[int, ...],
        target_duration_seconds: float,
        started_at: float,
        completed_at: float,
        player_id: int | None = None,
    ) -> int:
        return self._get_vocal_training_repository().record_exercise_attempt(
            level,
            score,
            target_midi_notes,
            target_duration_seconds,
            started_at,
            completed_at,
            player_id,
        )

    def get_vocal_exercise_attempts(
        self,
        player_id: int | None = None,
        level: VocalistLevel | None = None,
        exercise_type: VocalExerciseType | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        return self._get_vocal_training_repository().get_exercise_attempts(
            player_id, level, exercise_type, limit
        )

    def get_vocal_best_scores(
        self, level: VocalistLevel, player_id: int | None = None
    ) -> dict[VocalExerciseType, float]:
        return self._get_vocal_training_repository().get_best_exercise_scores(
            level, player_id
        )

    def record_vocal_assessment(
        self,
        result: VocalAssessmentResult,
        player_id: int | None = None,
    ) -> int:
        return self._get_vocal_training_repository().record_assessment(
            result, player_id
        )

    def get_vocal_assessments(
        self, player_id: int | None = None, limit: int | None = None
    ) -> list[dict[str, Any]]:
        return self._get_vocal_training_repository().get_assessments(player_id, limit)

    # Save the badges each player has earned.

    def reset_player_progress(
        self,
        player_id: int | None = None,
    ) -> None:
        """Reset all progress for one player without deleting the player."""
        players = self._get_player_repository()
        practice = self._get_practice_repository()
        ear_training = self._get_ear_training_repository()
        vocal_training = self._get_vocal_training_repository()

        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            resolved_player_id = self._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            players.reset_progress_records(conn, resolved_player_id)
            practice.delete_attempts_for_player(conn, resolved_player_id)
            ear_training.reset_player_progress_records(conn, resolved_player_id)
            vocal_training.reset_player_progress_records(conn, resolved_player_id)
