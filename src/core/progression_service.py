# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Coordinate persisted practice results and gamification progression."""

from __future__ import annotations

import time
from dataclasses import dataclass, replace
from typing import Protocol

from domain.gamification_policy import (
    SYSTEM_BADGES,
    GamificationPolicy,
    HeroBossProgress,
)
from core.persistence_ports import (
    AnalyticsQueryPort,
    EarTrainingPersistencePort,
    PlayerProgressPort,
    PracticePersistencePort,
)


class ProgressionPersistencePort(
    PracticePersistencePort,
    EarTrainingPersistencePort,
    PlayerProgressPort,
    AnalyticsQueryPort,
    Protocol,
):
    """Combined persistence capabilities required by progression workflows."""


@dataclass(frozen=True)
class _HeroBossRecord:
    """Storage-shaped Hero Boss counters used by the atomic practice write."""

    consecutive_notes: int
    consecutive_chords: int
    consecutive_arpeggios: int


@dataclass(frozen=True)
class ProgressionResult:
    """State changes produced after a progression transaction succeeds."""

    xp_earned: int
    user_profile: object
    hero_boss: HeroBossProgress
    unlocked_badge_ids: frozenset[str]


class ProgressionService:
    """Own practice XP, streak, Hero Boss, and badge progression rules."""

    def __init__(self, persistence: ProgressionPersistencePort) -> None:
        self._persistence = persistence

    def record_practice_attempt(
        self,
        *,
        user_profile: object,
        hero_boss: HeroBossProgress,
        unlocked_badge_ids: set[str],
        player_id: int,
        view_mode: str,
        trainer_submode: str,
        target_name: str,
        response_time_sec: float,
        is_correct: bool,
    ) -> ProgressionResult:
        """Persist a practice attempt atomically, then calculate badge unlocks."""
        next_streak = user_profile.current_streak + 1 if is_correct else 0
        xp_earned = GamificationPolicy.calculate_attempt_xp(
            is_correct=is_correct,
            response_time_sec=response_time_sec,
            streak=next_streak,
        )
        next_total_xp = user_profile.total_xp + xp_earned
        next_profile = replace(
            user_profile,
            total_xp=next_total_xp,
            user_level=GamificationPolicy.calculate_level(next_total_xp),
            current_streak=next_streak,
            last_practice_date=time.strftime("%Y-%m-%d"),
        )

        next_boss = None
        if view_mode == "TRAINER":
            notes = hero_boss.consecutive_notes_under_2s
            chords = hero_boss.consecutive_chords_under_2s
            arpeggios = hero_boss.consecutive_arpeggios_under_2s

            if trainer_submode == "SINGLE_NOTE":
                notes = notes + 1 if is_correct and response_time_sec <= 2.0 else 0
            elif trainer_submode == "STRUMMED_CHORD":
                chords = chords + 1 if is_correct and response_time_sec <= 2.0 else 0
            elif trainer_submode == "ARPEGGIO_CHORD":
                arpeggios = (
                    arpeggios + 1 if is_correct and response_time_sec <= 2.0 else 0
                )

            next_boss = HeroBossProgress(
                consecutive_notes_under_2s=notes,
                consecutive_chords_under_2s=chords,
                consecutive_arpeggios_under_2s=arpeggios,
                target_required_per_stage=hero_boss.target_required_per_stage,
            )

        self._persistence.record_practice_attempt(
            total_xp=next_profile.total_xp,
            user_level=next_profile.user_level,
            current_streak=next_profile.current_streak,
            last_practice_date=next_profile.last_practice_date,
            view_mode=view_mode,
            trainer_submode=trainer_submode,
            target_name=target_name,
            response_time_sec=response_time_sec,
            is_correct=is_correct,
            xp_earned=xp_earned,
            player_id=player_id,
            hero_boss=(
                _HeroBossRecord(
                    consecutive_notes=next_boss.consecutive_notes_under_2s,
                    consecutive_chords=next_boss.consecutive_chords_under_2s,
                    consecutive_arpeggios=next_boss.consecutive_arpeggios_under_2s,
                )
                if next_boss is not None
                else None
            ),
        )

        next_badges = set(unlocked_badge_ids)
        next_badges.update(
            self.evaluate_badges(
                user_profile=next_profile,
                hero_boss=next_boss or hero_boss,
                unlocked_badge_ids=next_badges,
                player_id=player_id,
            )
        )
        return ProgressionResult(
            xp_earned=xp_earned,
            user_profile=next_profile,
            hero_boss=next_boss or hero_boss,
            unlocked_badge_ids=frozenset(next_badges),
        )

    def record_ear_training_attempt(
        self,
        *,
        user_profile: object,
        hero_boss: HeroBossProgress,
        unlocked_badge_ids: set[str],
        player_id: int,
        view_mode: str,
        trainer_submode: str,
        target_name: str,
        response_time_sec: float,
        is_correct: bool,
        level: int,
        exercise_type: str,
        target_answer: str,
        submitted_answer: str,
        replay_count: int,
    ) -> ProgressionResult:
        """Persist Ear Training and profile progress without changing Hero Boss."""
        next_streak = user_profile.current_streak + 1 if is_correct else 0
        xp_earned = GamificationPolicy.calculate_attempt_xp(
            is_correct=is_correct,
            response_time_sec=response_time_sec,
            streak=next_streak,
        )
        next_total_xp = user_profile.total_xp + xp_earned
        next_profile = replace(
            user_profile,
            total_xp=next_total_xp,
            user_level=GamificationPolicy.calculate_level(next_total_xp),
            current_streak=next_streak,
            last_practice_date=time.strftime("%Y-%m-%d"),
        )

        self._persistence.record_ear_training_attempt(
            total_xp=next_profile.total_xp,
            user_level=next_profile.user_level,
            current_streak=next_profile.current_streak,
            last_practice_date=next_profile.last_practice_date,
            view_mode=view_mode,
            trainer_submode=trainer_submode,
            target_name=target_name,
            response_time_sec=response_time_sec,
            is_correct=is_correct,
            xp_earned=xp_earned,
            level=level,
            exercise_type=exercise_type,
            target_answer=target_answer,
            submitted_answer=submitted_answer,
            replay_count=replay_count,
            player_id=player_id,
        )

        next_badges = set(unlocked_badge_ids)
        next_badges.update(
            self.evaluate_badges(
                user_profile=next_profile,
                hero_boss=hero_boss,
                unlocked_badge_ids=next_badges,
                player_id=player_id,
            )
        )
        return ProgressionResult(
            xp_earned=xp_earned,
            user_profile=next_profile,
            hero_boss=hero_boss,
            unlocked_badge_ids=frozenset(next_badges),
        )

    def unlock_badge(
        self,
        badge_id: str,
        *,
        player_id: int,
        unlocked_badge_ids: set[str],
    ) -> bool:
        """Persist one manually requested badge unlock."""
        badge = next((item for item in SYSTEM_BADGES if item.id == badge_id), None)
        if (
            badge is None
            or not badge.available
            or badge_id in unlocked_badge_ids
        ):
            return False
        return self._persistence.unlock_badge(badge_id, player_id=player_id)

    def evaluate_badges(
        self,
        *,
        user_profile: object,
        hero_boss: HeroBossProgress,
        unlocked_badge_ids: set[str],
        player_id: int,
    ) -> set[str]:
        """Evaluate available badges using persisted analytics and current progress."""
        summary = self._persistence.get_analytics_summary(player_id=player_id)
        ear = (
            self._persistence.get_ear_training_analytics(player_id=player_id)
            if hasattr(self._persistence, "get_ear_training_analytics")
            else {}
        )

        trainer = summary.get("trainer_mode_breakdown", {})
        trainer_overall = summary.get("view_breakdown", {}).get("TRAINER", {})
        single = trainer.get("SINGLE_NOTE", {})
        strummed = trainer.get("STRUMMED_CHORD", {})
        arpeggio = trainer.get("ARPEGGIO_CHORD", {})
        exercises = ear.get("exercise_breakdown", {})
        answers = ear.get("answer_breakdown", {})

        def answer_correct(exercise: str, answer: str) -> int:
            return answers.get(exercise, {}).get(answer, {}).get("correct", 0)

        def interval_answer_correct(interval_name: str) -> bool:
            return any(
                values.get("correct", 0) > 0
                and answer.rsplit(" - ", 1)[-1].strip() == interval_name
                for exercise in (
                    "melodic_interval",
                    "harmonic_interval",
                    "interval_identification",
                )
                for answer, values in answers.get(exercise, {}).items()
            )

        interval_names = (
            "Minor Second",
            "Major Second",
            "Minor Third",
            "Major Third",
            "Perfect Fourth",
            "Tritone",
            "Perfect Fifth",
            "Minor Sixth",
            "Major Sixth",
            "Minor Seventh",
            "Major Seventh",
            "Perfect Octave",
        )
        interval_attempts: dict[str, dict[str, int]] = {}
        for exercise in (
            "melodic_interval",
            "harmonic_interval",
            "interval_identification",
        ):
            for answer, values in answers.get(exercise, {}).items():
                interval_name = answer.rsplit(" - ", 1)[-1].strip()
                if interval_name in interval_names:
                    totals = interval_attempts.setdefault(
                        interval_name,
                        {"attempts": 0, "correct": 0},
                    )
                    totals["attempts"] += values.get("attempts", 0)
                    totals["correct"] += values.get("correct", 0)

        identified_intervals = {
            name
            for name, totals in interval_attempts.items()
            if totals["attempts"] > 0 and totals["correct"] == totals["attempts"]
        }

        interval_correct = sum(
            exercises.get(exercise, {}).get("correct", 0)
            for exercise in (
                "melodic_interval",
                "harmonic_interval",
                "interval_identification",
            )
        )
        single_pitch_correct = exercises.get("single_note", {}).get(
            "correct", 0
        ) + exercises.get("note_identification", {}).get("correct", 0)
        chord_quality_targets_met = (
            answer_correct("chord_quality", "Major") > 0
            and answer_correct("chord_quality", "Minor") > 0
        )
        seventh_chord_targets_met = (
            answer_correct("chord_quality", "Dominant 7th") > 0
            and answer_correct("chord_quality", "Major 7th") > 0
        )

        fastest_note = single.get("fastest_correct_sec")
        trainer_attempts = trainer_overall.get("attempts", 0)
        trainer_accuracy = trainer_overall.get("accuracy_percentage", 0.0)

        badge_checks = {
            "tr_b1": single.get("correct", 0) >= 1,
            "tr_b2": single.get("correct_under_3s", 0) >= 10,
            "tr_b3": strummed.get("correct", 0) >= 5,
            "tr_i1": single.get("correct_under_2s", 0) >= 15,
            "tr_i2": (strummed.get("correct", 0) + arpeggio.get("correct", 0)) >= 20,
            "tr_i3": arpeggio.get("correct", 0) >= 10,
            "tr_a1": trainer_attempts >= 50 and trainer_accuracy >= 95.0,
            "tr_a2": fastest_note is not None and fastest_note < 1.0,
            "tr_a4": summary.get("recent_trainer_note_streak", 0) >= 25,
            "et_b1": ear.get("total_attempts", 0) >= 1,
            "et_b2": interval_answer_correct("Major Third"),
            "et_b3": chord_quality_targets_met,
            "et_i1": interval_correct >= 15,
            "et_i2": seventh_chord_targets_met,
            "et_i3": single_pitch_correct >= 10,
            "et_a1": ear.get("recent_correct_streak", 0) >= 20,
            "et_a2": exercises.get("chord_inversion", {}).get("correct", 0) >= 10,
            "et_a3": ear.get("total_attempts", 0) >= 50,
            "et_a4": len(identified_intervals) == 12,
            "an_b2": user_profile.total_xp >= 100,
            "an_b3": user_profile.current_streak >= 3,
            "an_i1": user_profile.user_level >= 5,
            "an_i3": summary.get("total_attempts", 0) >= 50,
            "an_a1": user_profile.user_level >= 10,
            "an_a3": user_profile.current_streak >= 14,
            "an_hero": hero_boss.is_boss_defeated,
        }

        available_ids = {badge.id for badge in SYSTEM_BADGES if badge.available}
        newly_unlocked: set[str] = set()
        for badge_id, condition in badge_checks.items():
            if (
                badge_id in available_ids
                and condition
                and badge_id not in unlocked_badge_ids
                and self._persistence.unlock_badge(
                    badge_id,
                    player_id=player_id,
                )
            ):
                newly_unlocked.add(badge_id)
        return newly_unlocked
