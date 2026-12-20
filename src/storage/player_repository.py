# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Player profiles, application settings, and player-scoped progress storage."""

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional, Set

from domain.instrument_definitions import InstrumentType, get_standard_configuration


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


class PlayerRepository:
    """Store player records and data owned by an individual player.

    DatabaseManager remains responsible for creating and configuring
    SQLite connections. This repository uses that shared connection factory.
    """

    def __init__(self, db_manager) -> None:
        self._db_manager = db_manager

    def get_players(self) -> List[PlayerData]:
        with self._db_manager._get_connection() as conn:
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
        with self._db_manager._get_connection() as conn:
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

        with self._db_manager._get_connection() as conn:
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
        with self._db_manager._get_connection() as conn:
            row = conn.execute(
                """
                SELECT setting_value
                FROM app_settings
                WHERE setting_key = 'active_player_id'
                """
            ).fetchone()

            return int(row["setting_value"]) if row else 1


    def set_active_player_id(self, player_id: int) -> None:
        with self._db_manager._get_connection() as conn:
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

    # Read and save application settings.


    def get_setting(
        self,
        key: str,
        default: Optional[str] = None,
    ) -> Optional[str]:
        """Retrieve a global application setting."""
        with self._db_manager._get_connection() as conn:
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

        with self._db_manager._get_connection() as conn:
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

        with self._db_manager._get_connection() as conn:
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
        with self._db_manager._get_connection() as conn:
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

    # Save instrument and tuning settings.


    def get_user_profile(
        self,
        player_id: Optional[int] = None,
    ) -> UserProfileData:
        player_id = self._resolve_player_id(player_id)

        with self._db_manager._get_connection() as conn:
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

        with self._db_manager._get_connection() as conn:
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

    # Save practice attempts and build analytics.


    def get_unlocked_badge_ids(
        self,
        player_id: Optional[int] = None,
    ) -> Set[str]:
        player_id = self._resolve_player_id(player_id)

        with self._db_manager._get_connection() as conn:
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

        with self._db_manager._get_connection() as conn:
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

    # Save progress for the Hero Boss challenge.


    def get_hero_boss_progress(
        self,
        player_id: Optional[int] = None,
    ) -> HeroBossData:
        player_id = self._resolve_player_id(player_id)

        with self._db_manager._get_connection() as conn:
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

        with self._db_manager._get_connection() as conn:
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

    # Reset practice progress for a player.

