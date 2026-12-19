# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/storage/db_manager.py
=========================
Thread-safe SQLite database manager for multi-player analytics,
practice logs, badge unlocks, and Hero Boss progression.
"""
import json

from domain.instrument_definitions import (
    InstrumentConfiguration,
    InstrumentType,
    get_standard_configuration,
)

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Set

from storage.path_utils import get_db_path


@dataclass
class UserProfileData:
    total_xp: int = 0
    user_level: int = 1
    current_streak: int = 0
    last_practice_date: str = ""


@dataclass
class HeroBossData:
    consecutive_notes: int = 0
    consecutive_chords: int = 0
    consecutive_arpeggios: int = 0


@dataclass
class PlayerData:
    id: int
    name: str
    created_at: str


class DatabaseManager:
    """Thread-safe SQLite DAO managing persistent application state."""

    _instance: Optional["DatabaseManager"] = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self.db_path = get_db_path()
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

    # ============================================================
    # DATABASE INITIALIZATION AND MIGRATION
    # ============================================================

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            version = conn.execute("PRAGMA user_version").fetchone()[0]

            if version < 1:
                self._migrate_to_multi_player(conn)

            if version < 2:
                self._migrate_to_instrument_configurations(conn)

            if version < 3:
                self._migrate_to_ear_training(conn)

            self._create_missing_rows(conn)

            conn.execute("PRAGMA user_version = 3")
            conn.commit()

    def _migrate_to_multi_player(self, conn: sqlite3.Connection) -> None:
        """Migrate the original single-player database without losing data."""

        existing_tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

        legacy_tables = [
            "user_profile",
            "practice_attempts",
            "unlocked_badges",
            "hero_boss_progress",
        ]

        for table in legacy_tables:
            if table in existing_tables:
                conn.execute(
                    f"ALTER TABLE {table} RENAME TO {table}_legacy"
                )
                existing_tables.add(f"{table}_legacy")

        self._create_schema(conn)

        now = datetime.now(timezone.utc).isoformat()

        # Create the original user's profile.
        conn.execute(
            """
            INSERT INTO players (id, name, created_at)
            VALUES (1, 'Player 1', ?)
            """,
            (now,),
        )

        # Migrate XP and profile information.
        if "user_profile_legacy" in existing_tables:
            row = conn.execute(
                "SELECT * FROM user_profile_legacy LIMIT 1"
            ).fetchone()

            if row:
                conn.execute(
                    """
                    INSERT INTO user_profile (
                        player_id, total_xp, user_level,
                        current_streak, last_practice_date
                    )
                    VALUES (1, ?, ?, ?, ?)
                    """,
                    (
                        row["total_xp"],
                        row["user_level"],
                        row["current_streak"],
                        row["last_practice_date"],
                    ),
                )

        # Migrate practice history.
        if "practice_attempts_legacy" in existing_tables:
            conn.execute(
                """
                INSERT INTO practice_attempts (
                    timestamp, view_mode, trainer_submode,
                    target_name, response_time_sec,
                    is_correct, xp_earned, player_id
                )
                SELECT
                    timestamp, view_mode, trainer_submode,
                    target_name, response_time_sec,
                    is_correct, xp_earned, 1
                FROM practice_attempts_legacy
                """
            )

        # Migrate badge unlocks.
        if "unlocked_badges_legacy" in existing_tables:
            conn.execute(
                """
                INSERT INTO unlocked_badges (
                    player_id, badge_id, unlocked_at
                )
                SELECT 1, badge_id, unlocked_at
                FROM unlocked_badges_legacy
                """
            )

        # Migrate Hero Boss progress.
        if "hero_boss_progress_legacy" in existing_tables:
            row = conn.execute(
                "SELECT * FROM hero_boss_progress_legacy LIMIT 1"
            ).fetchone()

            if row:
                conn.execute(
                    """
                    INSERT INTO hero_boss_progress (
                        player_id, consecutive_notes,
                        consecutive_chords, consecutive_arpeggios
                    )
                    VALUES (1, ?, ?, ?)
                    """,
                    (
                        row["consecutive_notes"],
                        row["consecutive_chords"],
                        row["consecutive_arpeggios"],
                    ),
                )

        # Persist the original player as the active player.
        conn.execute(
            """
            INSERT INTO app_settings (setting_key, setting_value)
            VALUES ('active_player_id', '1')
            """
        )

        # Remove temporary migration tables.
        for table in legacy_tables:
            legacy = f"{table}_legacy"
            if legacy in existing_tables:
                conn.execute(f"DROP TABLE {legacy}")

    def _migrate_to_instrument_configurations(
        self,
        conn: sqlite3.Connection,
    ) -> None:
        """Add persistent instrument configurations for every player."""

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS player_instrument_configurations (
                player_id INTEGER PRIMARY KEY,
                configuration_json TEXT NOT NULL,
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """
        )

        default_configuration = get_standard_configuration(
            InstrumentType.GUITAR
        )

        configuration_json = json.dumps(
            default_configuration.to_dict()
        )

        players = conn.execute(
            "SELECT id FROM players"
        ).fetchall()

        for player in players:
            conn.execute(
                """
                INSERT OR IGNORE INTO player_instrument_configurations (
                    player_id,
                    configuration_json
                )
                VALUES (?, ?)
                """,
                (player["id"], configuration_json),
            )

    def _migrate_to_ear_training(
        self,
        conn: sqlite3.Connection,
    ) -> None:
        """Add persistent Ear Training progression and attempt history."""

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ear_training_progress (
                player_id INTEGER PRIMARY KEY,
                current_level INTEGER NOT NULL DEFAULT 1,
                unlocked_level INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ear_training_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER NOT NULL,
                timestamp REAL NOT NULL,
                level INTEGER NOT NULL,
                exercise_type TEXT NOT NULL,
                target_answer TEXT NOT NULL,
                submitted_answer TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                response_time_sec REAL NOT NULL,
                replay_count INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_ear_training_attempts_player
            ON ear_training_attempts(player_id)
            """
        )

        now = datetime.now(timezone.utc).isoformat()

        conn.execute(
            """
            INSERT OR IGNORE INTO ear_training_progress (
                player_id,
                current_level,
                unlocked_level,
                updated_at
            )
            SELECT id, 1, 1, ?
            FROM players
            """,
            (now,),
        )

    def _create_schema(self, conn: sqlite3.Connection) -> None:
        """Create the multi-player schema within the caller's transaction."""

        statements = [
            """
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS user_profile (
                player_id INTEGER PRIMARY KEY,
                total_xp INTEGER NOT NULL DEFAULT 0,
                user_level INTEGER NOT NULL DEFAULT 1,
                current_streak INTEGER NOT NULL DEFAULT 0,
                last_practice_date TEXT DEFAULT '',
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS practice_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                view_mode TEXT NOT NULL,
                trainer_submode TEXT NOT NULL,
                target_name TEXT NOT NULL,
                response_time_sec REAL NOT NULL,
                is_correct INTEGER NOT NULL,
                xp_earned INTEGER NOT NULL,
                player_id INTEGER NOT NULL,
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS idx_attempts_player
            ON practice_attempts(player_id)
            """,
            """
            CREATE TABLE IF NOT EXISTS unlocked_badges (
                player_id INTEGER NOT NULL,
                badge_id TEXT NOT NULL,
                unlocked_at REAL NOT NULL,
                PRIMARY KEY (player_id, badge_id),
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS hero_boss_progress (
                player_id INTEGER PRIMARY KEY,
                consecutive_notes INTEGER NOT NULL DEFAULT 0,
                consecutive_chords INTEGER NOT NULL DEFAULT 0,
                consecutive_arpeggios INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """,
        ]

        for statement in statements:
            conn.execute(statement)

    def _create_missing_rows(self, conn: sqlite3.Connection) -> None:
        """Ensure every player has profile and Hero Boss records."""

        players = conn.execute("SELECT id FROM players").fetchall()

        if not players:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO players (id, name, created_at) VALUES (1, ?, ?)",
                ("Player 1", now),
            )
            players = conn.execute("SELECT id FROM players").fetchall()

        for player in players:
            player_id = player["id"]

            conn.execute(
                """
                INSERT OR IGNORE INTO user_profile (player_id)
                VALUES (?)
                """,
                (player_id,),
            )

            conn.execute(
                """
                INSERT OR IGNORE INTO hero_boss_progress (player_id)
                VALUES (?)
                """,
                (player_id,),
            )

            conn.execute(
                """
                INSERT OR IGNORE INTO ear_training_progress (
                    player_id,
                    current_level,
                    unlocked_level,
                    updated_at
                )
                VALUES (?, 1, 1, ?)
                """,
                (
                    player_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

            conn.execute(
                """
                INSERT OR IGNORE INTO player_instrument_configurations (
                    player_id,
                    configuration_json
                )
                VALUES (?, ?)
                """,
                (
                    player_id,
                    json.dumps(
                        get_standard_configuration(
                            InstrumentType.GUITAR
                        ).to_dict()
                    ),
                ),
            )

        conn.execute(
            """
            INSERT OR IGNORE INTO app_settings (
                setting_key, setting_value
            )
            VALUES ('active_player_id', '1')
            """
        )

    # ============================================================
    # PLAYER MANAGEMENT
    # ============================================================

    def get_players(self) -> List[PlayerData]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT id, name, created_at FROM players ORDER BY id"
            ).fetchall()

            return [
                PlayerData(
                    id=row["id"],
                    name=row["name"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    def get_player(self, player_id: int) -> Optional[PlayerData]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, name, created_at
                FROM players
                WHERE id = ?
                """,
                (player_id,),
            ).fetchone()

            if row is None:
                return None

            return PlayerData(
                id=row["id"],
                name=row["name"],
                created_at=row["created_at"],
            )

    def create_player(self, name: str) -> int:
        name = name.strip()

        if not name:
            raise ValueError("Player name cannot be empty.")

        now = datetime.now(timezone.utc).isoformat()

        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO players (name, created_at)
                VALUES (?, ?)
                """,
                (name, now),
            )

            player_id = cursor.lastrowid

            conn.execute(
                "INSERT INTO user_profile (player_id) VALUES (?)",
                (player_id,),
            )

            conn.execute(
                "INSERT INTO hero_boss_progress (player_id) VALUES (?)",
                (player_id,),
            )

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
                (
                    player_id,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

            default_configuration = get_standard_configuration(
                InstrumentType.GUITAR
            )

            conn.execute(
                """
                INSERT INTO player_instrument_configurations (
                    player_id,
                    configuration_json
                )
                VALUES (?, ?)
                """,
                (
                    player_id,
                    json.dumps(default_configuration.to_dict()),
                ),
            )

            conn.execute(
                """
                UPDATE app_settings
                SET setting_value = ?
                WHERE setting_key = 'active_player_id'
                """,
                (str(player_id),),
            )

            conn.commit()
            return player_id

    def get_active_player_id(self) -> int:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT setting_value
                FROM app_settings
                WHERE setting_key = 'active_player_id'
                """
            ).fetchone()

            return int(row["setting_value"]) if row else 1

    def set_active_player_id(self, player_id: int) -> None:
        with self._get_connection() as conn:
            exists = conn.execute(
                "SELECT id FROM players WHERE id = ?",
                (player_id,),
            ).fetchone()

            if exists is None:
                raise ValueError(f"Player {player_id} does not exist.")

            conn.execute(
                """
                UPDATE app_settings
                SET setting_value = ?
                WHERE setting_key = 'active_player_id'
                """,
                (str(player_id),),
            )

            conn.commit()

    # ============================================================
    # APPLICATION SETTINGS
    # ============================================================

    def get_setting(
        self,
        key: str,
        default: Optional[str] = None,
    ) -> Optional[str]:
        """Retrieve a global application setting."""
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT setting_value
                FROM app_settings
                WHERE setting_key = ?
                """,
                (key,),
            ).fetchone()

            return row["setting_value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        """Insert or update a global application setting."""
        if not key.strip():
            raise ValueError("Setting key cannot be empty.")

        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (setting_key, setting_value)
                VALUES (?, ?)
                ON CONFLICT(setting_key)
                DO UPDATE SET setting_value = excluded.setting_value
                """,
                (key, value),
            )

            conn.commit()

    def rename_player(self, player_id: int, name: str) -> None:
        """Rename an existing player without changing their progress."""
        name = name.strip()

        if not name:
            raise ValueError("Player name cannot be empty.")

        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE players
                SET name = ?
                WHERE id = ?
                """,
                (name, player_id),
            )

            if cursor.rowcount == 0:
                raise ValueError(f"Player {player_id} does not exist.")

            conn.commit()

    def delete_player(self, player_id: int) -> int:
        """
        Delete a player and all associated data.

        If the deleted player was active, the first remaining player
        becomes active.

        Returns the ID of the resulting active player.
        """
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            player = conn.execute(
                "SELECT id FROM players WHERE id = ?",
                (player_id,),
            ).fetchone()

            if player is None:
                raise ValueError(f"Player {player_id} does not exist.")

            player_count = conn.execute(
                "SELECT COUNT(*) FROM players"
            ).fetchone()[0]

            if player_count <= 1:
                raise ValueError(
                    "Cannot delete the last remaining player."
                )

            active_row = conn.execute(
                """
                SELECT setting_value
                FROM app_settings
                WHERE setting_key = 'active_player_id'
                """
            ).fetchone()

            active_player_id = (
                int(active_row["setting_value"])
                if active_row
                else 1
            )

            if player_id == active_player_id:
                replacement = conn.execute(
                    """
                    SELECT id
                    FROM players
                    WHERE id != ?
                    ORDER BY id
                    LIMIT 1
                    """,
                    (player_id,),
                ).fetchone()

                new_active_player_id = replacement["id"]

                conn.execute(
                    """
                    UPDATE app_settings
                    SET setting_value = ?
                    WHERE setting_key = 'active_player_id'
                    """,
                    (str(new_active_player_id),),
                )
            else:
                new_active_player_id = active_player_id

            conn.execute(
                "DELETE FROM players WHERE id = ?",
                (player_id,),
            )

            conn.commit()

            return new_active_player_id

    def _resolve_player_id(self, player_id: Optional[int]) -> int:
        resolved = (
            self.get_active_player_id()
            if player_id is None
            else player_id
        )

        if self.get_player(resolved) is None:
            raise ValueError(f"Player {resolved} does not exist.")

        return resolved

    # ============================================================
    # INSTRUMENT CONFIGURATION
    # ============================================================

    def get_instrument_configuration(
        self,
        player_id: Optional[int] = None,
    ) -> InstrumentConfiguration:
        """Return the saved instrument configuration for a player."""

        resolved_player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT configuration_json
                FROM player_instrument_configurations
                WHERE player_id = ?
                """,
                (resolved_player_id,),
            ).fetchone()

            if row is None:
                configuration = get_standard_configuration(
                    InstrumentType.GUITAR
                )

                conn.execute(
                    """
                    INSERT INTO player_instrument_configurations (
                        player_id,
                        configuration_json
                    )
                    VALUES (?, ?)
                    """,
                    (
                        resolved_player_id,
                        json.dumps(configuration.to_dict()),
                    ),
                )

                conn.commit()
                return configuration

            data = json.loads(row["configuration_json"])
            return InstrumentConfiguration.from_dict(data)

    def save_instrument_configuration(
        self,
        configuration: InstrumentConfiguration,
        player_id: Optional[int] = None,
    ) -> None:
        """Save an instrument configuration for a specific player."""

        if not isinstance(configuration, InstrumentConfiguration):
            raise TypeError(
                "configuration must be an InstrumentConfiguration."
            )

        resolved_player_id = self._resolve_player_id(player_id)

        configuration_json = json.dumps(configuration.to_dict())

        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO player_instrument_configurations (
                    player_id,
                    configuration_json
                )
                VALUES (?, ?)
                ON CONFLICT(player_id)
                DO UPDATE SET
                    configuration_json = excluded.configuration_json
                """,
                (resolved_player_id, configuration_json),
            )

            conn.commit()

    # ============================================================
    # PROFILE AND XP OPERATIONS
    # ============================================================

    def get_user_profile(
        self,
        player_id: Optional[int] = None,
    ) -> UserProfileData:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT total_xp, user_level,
                current_streak, last_practice_date
                FROM user_profile
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchone()

            if row:
                return UserProfileData(
                    total_xp=row["total_xp"],
                    user_level=row["user_level"],
                    current_streak=row["current_streak"],
                    last_practice_date=row["last_practice_date"],
                )

            return UserProfileData()

    def update_user_profile(
        self,
        total_xp: int,
        user_level: int,
        current_streak: int,
        last_practice_date: str,
        player_id: Optional[int] = None,
    ) -> None:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE user_profile
                SET total_xp = ?,
                    user_level = ?,
                    current_streak = ?,
                    last_practice_date = ?
                WHERE player_id = ?
                """,
                (
                    total_xp,
                    user_level,
                    current_streak,
                    last_practice_date,
                    player_id,
                ),
            )

            conn.commit()

    # ============================================================
    # ATTEMPT LOGGING AND ANALYTICS
    # ============================================================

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
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO practice_attempts (
                    timestamp, view_mode, trainer_submode,
                    target_name, response_time_sec,
                    is_correct, xp_earned, player_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    time.time(),
                    view_mode,
                    trainer_submode,
                    target_name,
                    response_time_sec,
                    1 if is_correct else 0,
                    xp_earned,
                    player_id,
                ),
            )

            conn.commit()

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

    # ============================================================
    # EAR TRAINING PROGRESSION AND ANALYTICS
    # ============================================================

    def get_ear_training_progress(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, int]:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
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
        player_id = self._resolve_player_id(player_id)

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

        with self._get_connection() as conn:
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

            conn.commit()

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
        player_id = self._resolve_player_id(player_id)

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
            or response_time_sec < 0
        ):
            raise ValueError("Response time must be non-negative.")

        if (
            isinstance(replay_count, bool)
            or not isinstance(replay_count, int)
            or replay_count < 0
        ):
            raise ValueError("Replay count must be a non-negative integer.")

        with self._get_connection() as conn:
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

            conn.commit()

    def get_ear_training_attempts(
        self,
        player_id: Optional[int] = None,
        limit: Optional[int] = None,
        level: Optional[int] = None,
        exercise_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        player_id = self._resolve_player_id(player_id)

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

        with self._get_connection() as conn:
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

    # ============================================================
    # BADGE UNLOCKS
    # ============================================================

    def get_unlocked_badge_ids(
        self,
        player_id: Optional[int] = None,
    ) -> Set[str]:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT badge_id
                FROM unlocked_badges
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchall()

            return {row["badge_id"] for row in rows}

    def unlock_badge(
        self,
        badge_id: str,
        player_id: Optional[int] = None,
    ) -> bool:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO unlocked_badges (
                    player_id, badge_id, unlocked_at
                )
                VALUES (?, ?, ?)
                """,
                (player_id, badge_id, time.time()),
            )

            conn.commit()
            return cursor.rowcount == 1

    # ============================================================
    # HERO BOSS PROGRESS
    # ============================================================

    def get_hero_boss_progress(
        self,
        player_id: Optional[int] = None,
    ) -> HeroBossData:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT consecutive_notes,
                    consecutive_chords,
                    consecutive_arpeggios
                FROM hero_boss_progress
                WHERE player_id = ?
                """,
                (player_id,),
            ).fetchone()

            if row:
                return HeroBossData(
                    consecutive_notes=row["consecutive_notes"],
                    consecutive_chords=row["consecutive_chords"],
                    consecutive_arpeggios=row["consecutive_arpeggios"],
                )

            return HeroBossData()

    def update_hero_boss_progress(
        self,
        notes: int,
        chords: int,
        arpeggios: int,
        player_id: Optional[int] = None,
    ) -> None:
        player_id = self._resolve_player_id(player_id)

        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE hero_boss_progress
                SET consecutive_notes = ?,
                    consecutive_chords = ?,
                    consecutive_arpeggios = ?
                WHERE player_id = ?
                """,
                (notes, chords, arpeggios, player_id),
            )

            conn.commit()

    # ============================================================
    # RESET PLAYER PROGRESS
    # ============================================================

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
