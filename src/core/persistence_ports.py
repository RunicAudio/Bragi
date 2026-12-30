# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Application-facing persistence contracts.

These protocols describe the capabilities consumed by application services.
The storage layer can satisfy them structurally without application code
depending on DatabaseManager or concrete repository implementations.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Protocol

from domain.instrument_definitions import InstrumentConfiguration
from domain.vocal_progression import VocalAssessmentResult
from domain.vocal_training import VocalExerciseType, VocalistLevel

if TYPE_CHECKING:
    from domain.vocal_scoring import VocalExerciseScore


class PlayerRecord(Protocol):
    """Read-only shape of a persisted player record."""

    id: int
    name: str
    created_at: str


class UserProfile(Protocol):
    """Read-only shape of a player's progression summary."""

    total_xp: int
    user_level: int
    current_streak: int
    last_practice_date: str


class HeroBossProgress(Protocol):
    """Read-only shape of a player's Hero Boss counters."""

    consecutive_notes: int
    consecutive_chords: int
    consecutive_arpeggios: int


class AudioSettingsPort(Protocol):
    """Persistence required by audio-device configuration."""

    def get_setting(self, key: str, default: str | None = None) -> str | None: ...

    def set_setting(self, key: str, value: str) -> None: ...


class PlayerManagementPort(Protocol):
    """Player selection and account lifecycle persistence."""

    def get_players(self) -> Sequence[PlayerRecord]: ...

    def get_player(self, player_id: int) -> PlayerRecord | None: ...

    def create_player(self, name: str) -> int: ...

    def get_active_player_id(self) -> int: ...

    def set_active_player_id(self, player_id: int) -> None: ...

    def rename_player(self, player_id: int, name: str) -> None: ...

    def delete_player(self, player_id: int) -> int: ...


class PlayerProgressPort(Protocol):
    """Player profile, badge, and Hero Boss persistence."""

    def get_user_profile(self, player_id: int | None = None) -> UserProfile: ...

    def update_user_profile(
        self,
        total_xp: int,
        user_level: int,
        current_streak: int,
        last_practice_date: str,
        player_id: int | None = None,
    ) -> None: ...

    def get_unlocked_badge_ids(self, player_id: int | None = None) -> set[str]: ...

    def unlock_badge(self, badge_id: str, player_id: int | None = None) -> bool: ...

    def get_hero_boss_progress(
        self, player_id: int | None = None
    ) -> HeroBossProgress: ...

    def update_hero_boss_progress(
        self,
        notes: int,
        chords: int,
        arpeggios: int,
        player_id: int | None = None,
    ) -> None: ...

    def reset_player_progress(self, player_id: int | None = None) -> None: ...


class PracticePersistencePort(Protocol):
    """Atomic persistence of a practice result and related progression."""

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
        hero_boss: HeroBossProgress | None = None,
    ) -> None: ...


class EarTrainingPersistencePort(Protocol):
    """Ear Training progress, attempt history, and analytics persistence."""

    def get_ear_training_progress(
        self, player_id: int | None = None
    ) -> dict[str, int]: ...

    def update_ear_training_progress(
        self,
        current_level: int,
        unlocked_level: int,
        player_id: int | None = None,
    ) -> None: ...

    def get_ear_training_attempts(
        self,
        player_id: int | None = None,
        limit: int | None = None,
        level: int | None = None,
        exercise_type: str | None = None,
    ) -> list[dict[str, Any]]: ...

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
    ) -> None: ...


class VocalTrainingPersistencePort(Protocol):
    """Vocal Trainer curriculum, exercise history, and assessment persistence."""

    def get_vocal_training_progress(
        self, player_id: int | None = None
    ) -> dict[str, int]: ...

    def set_vocal_training_level(
        self, level: VocalistLevel, player_id: int | None = None
    ) -> None: ...

    def record_vocal_exercise_attempt(
        self,
        level: VocalistLevel,
        score: VocalExerciseScore,
        target_midi_notes: tuple[int, ...],
        target_duration_seconds: float,
        started_at: float,
        completed_at: float,
        player_id: int | None = None,
    ) -> int: ...

    def get_vocal_exercise_attempts(
        self,
        player_id: int | None = None,
        level: VocalistLevel | None = None,
        exercise_type: VocalExerciseType | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]: ...

    def get_vocal_best_scores(
        self, level: VocalistLevel, player_id: int | None = None
    ) -> dict[VocalExerciseType, float]: ...

    def record_vocal_assessment(
        self,
        result: VocalAssessmentResult,
        player_id: int | None = None,
    ) -> int: ...

    def get_vocal_assessments(
        self, player_id: int | None = None, limit: int | None = None
    ) -> list[dict[str, Any]]: ...


class AnalyticsQueryPort(Protocol):
    """Read-only analytics queries used to build progress dashboards."""

    def get_analytics_summary(
        self, player_id: int | None = None
    ) -> dict[str, Any]: ...

    def get_ear_training_analytics(
        self, player_id: int | None = None
    ) -> dict[str, Any]: ...


class InstrumentConfigurationPort(Protocol):
    """Persistence for a player's active instrument configuration."""

    def get_instrument_configuration(
        self, player_id: int | None = None
    ) -> InstrumentConfiguration: ...

    def save_instrument_configuration(
        self,
        configuration: InstrumentConfiguration,
        player_id: int | None = None,
    ) -> None: ...
