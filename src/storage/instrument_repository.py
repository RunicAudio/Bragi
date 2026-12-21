# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Persist per-player instrument configurations in SQLite."""

import json

from domain.instrument_definitions import (
    InstrumentConfiguration,
    InstrumentType,
    get_standard_configuration,
)


class InstrumentRepository:
    """Handle persistence of player instrument configurations."""

    def __init__(self, db_manager) -> None:
        self._db_manager = db_manager

    def create_default_configuration(
        self,
        conn,
        player_id: int,
    ) -> None:
        """Create the default guitar configuration in the caller's transaction."""
        configuration = get_standard_configuration(InstrumentType.GUITAR)
        conn.execute(
            """
            INSERT INTO player_instrument_configurations (
                player_id,
                configuration_json
            )
            VALUES (?, ?)
            """,
            (player_id, json.dumps(configuration.to_dict())),
        )

    def get_instrument_configuration(
        self,
        player_id: int | None = None,
    ) -> InstrumentConfiguration:
        """Return the saved instrument configuration for a player."""
        with self._db_manager._get_connection() as conn:
            resolved_player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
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

                return configuration

            data = json.loads(row["configuration_json"])
            return InstrumentConfiguration.from_dict(data)

    def save_instrument_configuration(
        self,
        configuration: InstrumentConfiguration,
        player_id: int | None = None,
    ) -> None:
        """Save an instrument configuration for a specific player."""
        if not isinstance(configuration, InstrumentConfiguration):
            raise TypeError(
                "configuration must be an InstrumentConfiguration."
            )

        configuration_json = json.dumps(configuration.to_dict())

        with self._db_manager._get_connection() as conn:
            resolved_player_id = self._db_manager._resolve_player_id_in_connection(
                conn,
                player_id,
            )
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

