# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Persist trainer practice attempts in SQLite."""

import math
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
        with self._db_manager._get_connection() as conn:
            resolved_player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
            self.log_attempt_in_connection(
                conn,
                view_mode,
                trainer_submode,
                target_name,
                response_time_sec,
                is_correct,
                xp_earned,
                resolved_player_id,
            )

    def log_attempt_in_connection(
        self,
        conn,
        view_mode: str,
        trainer_submode: str,
        target_name: str,
        response_time_sec: float,
        is_correct: bool,
        xp_earned: int,
        player_id: int,
    ) -> None:
        """Insert a validated practice attempt using the caller's transaction."""
        for field_name, value in (
            ("view_mode", view_mode),
            ("trainer_submode", trainer_submode),
            ("target_name", target_name),
        ):
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string.")
            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty.")

        if (
            isinstance(response_time_sec, bool)
            or not isinstance(response_time_sec, (int, float))
        ):
            raise TypeError("response_time_sec must be a number.")
        if not math.isfinite(response_time_sec) or response_time_sec < 0:
            raise ValueError(
                "response_time_sec must be finite and non-negative."
            )

        if not isinstance(is_correct, bool):
            raise TypeError("is_correct must be a boolean.")

        if isinstance(xp_earned, bool) or not isinstance(xp_earned, int):
            raise TypeError("xp_earned must be an integer.")
        if xp_earned < 0:
            raise ValueError("xp_earned cannot be negative.")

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

    def delete_attempts_for_player(self, conn, player_id: int) -> None:
        """Delete trainer attempts using the caller's transaction."""
        conn.execute(
            "DELETE FROM practice_attempts WHERE player_id = ?",
            (player_id,),
        )
