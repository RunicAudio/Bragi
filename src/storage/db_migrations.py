# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Own schema creation and versioned database migrations."""

import json
import sqlite3
from datetime import datetime, timezone

from domain.instrument_definitions import (
    InstrumentType,
    get_standard_configuration,
)


class DatabaseMigrations:
    """Run schema changes using a connection supplied by DatabaseManager."""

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
                conn.execute(f"ALTER TABLE {table} RENAME TO {table}_legacy")
                existing_tables.add(f"{table}_legacy")

        self._create_schema(conn)

        now = datetime.now(timezone.utc).isoformat()

        # Create a profile for the player already stored in the old database.
        conn.execute(
            """
            INSERT INTO players (id, name, created_at)
            VALUES (1, 'Player 1', ?)
            """,
            (now,),
        )

        # Copy experience points and profile details into the new tables.
        if "user_profile_legacy" in existing_tables:
            row = conn.execute("SELECT * FROM user_profile_legacy LIMIT 1").fetchone()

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

        # Copy the player's practice history into the new tables.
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

        # Copy the badges the player has already earned.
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

        # Copy the player's Hero Boss challenge progress.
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

        # Set the original player as the active player.
        conn.execute(
            """
            INSERT INTO app_settings (setting_key, setting_value)
            VALUES ('active_player_id', '1')
            """
        )

        # Remove the temporary tables after their data has been copied.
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

        default_configuration = get_standard_configuration(InstrumentType.GUITAR)

        configuration_json = json.dumps(default_configuration.to_dict())

        players = conn.execute("SELECT id FROM players").fetchall()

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

    def _migrate_to_vocal_training(self, conn: sqlite3.Connection) -> None:
        """Add player-scoped Vocal Trainer progression, attempts, and assessments."""
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vocal_training_progress (
                player_id INTEGER PRIMARY KEY,
                current_level INTEGER NOT NULL DEFAULT 1
                    CHECK (current_level BETWEEN 1 AND 4),
                unlocked_level INTEGER NOT NULL DEFAULT 1
                    CHECK (unlocked_level BETWEEN 1 AND 4),
                updated_at TEXT NOT NULL,
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vocal_exercise_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER NOT NULL,
                timestamp REAL NOT NULL,
                level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
                exercise_type TEXT NOT NULL,
                target_midi_notes_json TEXT NOT NULL,
                target_duration_seconds REAL NOT NULL,
                started_at REAL NOT NULL,
                completed_at REAL NOT NULL,
                overall_score REAL NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
                pitch_accuracy_score REAL NOT NULL
                    CHECK (pitch_accuracy_score BETWEEN 0 AND 100),
                duration_coverage_score REAL NOT NULL
                    CHECK (duration_coverage_score BETWEEN 0 AND 100),
                stability_score REAL NOT NULL CHECK (stability_score BETWEEN 0 AND 100),
                completion_score REAL NOT NULL
                    CHECK (completion_score BETWEEN 0 AND 100),
                note_scores_json TEXT NOT NULL,
                voiced_frame_count INTEGER NOT NULL CHECK (voiced_frame_count >= 0),
                total_frame_count INTEGER NOT NULL CHECK (total_frame_count >= 0),
                CHECK (completed_at >= started_at),
                CHECK (voiced_frame_count <= total_frame_count),
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_vocal_attempts_player_exercise
            ON vocal_exercise_attempts(player_id, exercise_type)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_vocal_attempts_player_timestamp
            ON vocal_exercise_attempts(player_id, timestamp)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vocal_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER NOT NULL,
                timestamp REAL NOT NULL,
                level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
                overall_score REAL NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
                passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
                missing_exercises_json TEXT NOT NULL,
                unlocked_level INTEGER NOT NULL CHECK (unlocked_level BETWEEN 1 AND 4),
                FOREIGN KEY (player_id)
                    REFERENCES players(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_vocal_assessments_player_timestamp
            ON vocal_assessments(player_id, timestamp)
            """
        )
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT OR IGNORE INTO vocal_training_progress (
                player_id, current_level, unlocked_level, updated_at
            )
            SELECT id, 1, 1, ? FROM players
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
                        get_standard_configuration(InstrumentType.GUITAR).to_dict()
                    ),
                ),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO vocal_training_progress (
                    player_id, current_level, unlocked_level, updated_at
                )
                VALUES (?, 1, 1, ?)
                """,
                (player_id, datetime.now(timezone.utc).isoformat()),
            )

        conn.execute(
            """
            INSERT OR IGNORE INTO app_settings (
                setting_key, setting_value
            )
            VALUES ('active_player_id', '1')
            """
        )
