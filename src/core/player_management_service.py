# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Coordinate player lifecycle and load player-scoped application data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from core.persistence_ports import (
    InstrumentConfigurationPort,
    PlayerManagementPort,
    PlayerProgressPort,
)
from domain.gamification_policy import HeroBossProgress
from domain.instrument_definitions import InstrumentConfiguration


class PlayerLifecyclePort(
    PlayerManagementPort,
    PlayerProgressPort,
    InstrumentConfigurationPort,
    Protocol,
):
    """Combined persistence capabilities required by player lifecycle workflows."""


@dataclass(frozen=True)
class PlayerProgressSnapshot:
    """Player-scoped data required by AppState after a lifecycle operation."""

    instrument_configuration: InstrumentConfiguration
    user_profile: object
    unlocked_badge_ids: frozenset[str]
    hero_boss: HeroBossProgress


class PlayerManagementService:
    """Own player persistence workflows and assemble active-player state."""

    def __init__(self, persistence: PlayerLifecyclePort) -> None:
        self._persistence = persistence

    def get_active_player_id(self) -> int:
        return self._persistence.get_active_player_id()

    def load_player_data(self, player_id: int) -> PlayerProgressSnapshot:
        """Load a consistent set of player-scoped state from persistence."""
        configuration = self._persistence.get_instrument_configuration(
            player_id=player_id
        )
        profile = self._persistence.get_user_profile(player_id=player_id)
        badges = self._persistence.get_unlocked_badge_ids(player_id=player_id)
        boss_data = self._persistence.get_hero_boss_progress(player_id=player_id)
        hero_boss = HeroBossProgress(
            consecutive_notes_under_2s=boss_data.consecutive_notes,
            consecutive_chords_under_2s=boss_data.consecutive_chords,
            consecutive_arpeggios_under_2s=boss_data.consecutive_arpeggios,
        )
        return PlayerProgressSnapshot(
            instrument_configuration=configuration,
            user_profile=profile,
            unlocked_badge_ids=frozenset(badges),
            hero_boss=hero_boss,
        )

    def switch_player(self, player_id: int, current_player_id: int) -> bool:
        """Persist a new active player selection when it changes."""
        if player_id == current_player_id:
            return False
        self._persistence.set_active_player_id(player_id)
        return True

    def reset_player_progress(self, player_id: int) -> None:
        self._persistence.reset_player_progress(player_id=player_id)

    def rename_player(self, player_id: int, name: str) -> None:
        self._persistence.rename_player(player_id, name)

    def delete_player(self, player_id: int) -> int:
        return self._persistence.delete_player(player_id)
