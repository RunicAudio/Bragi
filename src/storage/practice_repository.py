# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Persist trainer practice attempts in SQLite."""

import time
from typing import Optional


class PracticeRepository:
    """Handle persistence of trainer practice attempts."""

    def __init__(self, db_manager) -> None:
        self._db_manager = db_manager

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
        resolved_player_id = self._db_manager._resolve_player_id(player_id)

        with self._db_manager._get_connection() as conn:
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
                    resolved_player_id,
                ),
            )

            conn.commit()
