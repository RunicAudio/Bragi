# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Read practice and Ear Training analytics from SQLite."""

from typing import Any, Dict, Optional


class AnalyticsRepository:
    """Build player-scoped practice and Ear Training analytics."""

    def __init__(self, db_manager) -> None:
        self._db_manager = db_manager

    def get_analytics_summary(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Return player-scoped practice totals and actionable performance breakdowns."""
        with self._db_manager._get_connection() as conn:
            player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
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
                GROUP BY date(timestamp, 'unixepoch', 'localtime')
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

    def get_ear_training_analytics(
        self,
        player_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        with self._db_manager._get_connection() as conn:
            player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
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
