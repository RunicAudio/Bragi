# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Render an instrument-aware, horizontally scrollable fretboard."""

import flet as ft

from domain.fretboard_engine import FretboardEngine, FretboardPosition
from domain.instrument_definitions import InstrumentConfiguration


class FretboardVisualizer(ft.Container):
    """Display configured strings and frets with efficient live highlights."""

    def __init__(
        self,
        configuration: InstrumentConfiguration,
        pitch_classes: set[int] | None = None,
        target_midi_number: int | None = None,
        live_midi_number: int | None = None,
        live_is_acceptable: bool | None = None,
        start_fret: int = 0,
        end_fret: int | None = None,
    ) -> None:
        if end_fret is None:
            end_fret = configuration.fret_count
        if (
            not isinstance(start_fret, int)
            or isinstance(start_fret, bool)
            or start_fret < 0
            or not isinstance(end_fret, int)
            or isinstance(end_fret, bool)
            or end_fret < start_fret
            or end_fret > configuration.fret_count
        ):
            raise ValueError("Invalid fretboard display range.")

        # Display the highest-pitched string at the top, as in standard
        # tablature. Sorting by pitch also places a banjo's short fifth
        # string in its natural upper position.
        display_strings = sorted(
            configuration.strings,
            key=lambda string: string.midi_number,
            reverse=True,
        )

        positions = FretboardEngine(configuration).positions(
            start_fret,
            end_fret,
        )
        position_lookup = {
            (position.string_number, position.fret): position
            for position in positions
        }
        position_cells: dict[tuple[int, int], ft.Container] = {}

        fret_columns: list[ft.Control] = [
            ft.Column(
                controls=[
                    self._cell("Fret", is_header=True),
                    *[
                        self._cell(
                            f"S{string.string_number}",
                            is_header=True,
                        )
                        for string in display_strings
                    ],
                ],
                spacing=2,
                tight=True,
            )
        ]

        for fret in range(start_fret, end_fret + 1):
            cells: list[ft.Control] = [
                self._cell(str(fret), is_header=True)
            ]
            for string in display_strings:
                position = position_lookup.get((string.string_number, fret))
                if position is None:
                    cells.append(ft.Container(width=34, height=32))
                    continue

                cell = self._cell(position.note_name)
                position_cells[(string.string_number, fret)] = cell
                cells.append(cell)

            fret_columns.append(
                ft.Column(controls=cells, spacing=2, tight=True)
            )

        super().__init__(
            content=ft.Row(
                controls=fret_columns,
                spacing=2,
                scroll=ft.ScrollMode.AUTO,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            padding=8,
            border=ft.Border.all(
                1,
                ft.Colors.with_opacity(0.25, ft.Colors.WHITE),
            ),
            border_radius=8,
            height=260,
        )

        self._position_lookup = position_lookup
        self._position_cells = position_cells
        self._highlighted_pitch_classes: set[int] = set()
        self._target_midi_number: int | None = None
        self._live_midi_number: int | None = None
        self._live_is_acceptable: bool | None = None
        self.set_highlights(
            pitch_classes=pitch_classes,
            target_midi_number=target_midi_number,
            live_midi_number=live_midi_number,
            live_is_acceptable=live_is_acceptable,
        )

    def set_highlights(
        self,
        pitch_classes: set[int] | None = None,
        target_midi_number: int | None = None,
        live_midi_number: int | None = None,
        live_is_acceptable: bool | None = None,
    ) -> None:
        """Update note highlights without rebuilding the fretboard controls."""
        highlighted_pcs = set(pitch_classes or ())
        if any(
            not isinstance(pc, int)
            or isinstance(pc, bool)
            or not 0 <= pc <= 11
            for pc in highlighted_pcs
        ):
            raise ValueError("Highlighted pitch classes must be from 0 to 11.")

        for label, midi_number in (
            ("target_midi_number", target_midi_number),
            ("live_midi_number", live_midi_number),
        ):
            if midi_number is not None and (
                not isinstance(midi_number, int)
                or isinstance(midi_number, bool)
                or not 0 <= midi_number <= 127
            ):
                raise ValueError(f"{label} must be an integer from 0 to 127.")

        if (
            live_is_acceptable is not None
            and not isinstance(live_is_acceptable, bool)
        ):
            raise ValueError("live_is_acceptable must be a boolean or None.")

        previous_keys = (
            self._highlighted_cell_keys(
                self._highlighted_pitch_classes,
                self._target_midi_number,
                self._live_midi_number,
            )
        )
        self._highlighted_pitch_classes = highlighted_pcs
        self._target_midi_number = target_midi_number
        self._live_midi_number = live_midi_number
        self._live_is_acceptable = live_is_acceptable
        current_keys = self._highlighted_cell_keys(
            highlighted_pcs,
            target_midi_number,
            live_midi_number,
        )

        for key in previous_keys | current_keys:
            cell = self._position_cells.get(key)
            position = self._position_lookup.get(key)
            if cell is not None and position is not None:
                self._apply_position_style(cell, position)

    def _highlighted_cell_keys(
        self,
        pitch_classes: set[int],
        target_midi_number: int | None,
        live_midi_number: int | None,
    ) -> set[tuple[int, int]]:
        return {
            key
            for key, position in self._position_lookup.items()
            if (
                position.pitch_class in pitch_classes
                or position.midi_number == target_midi_number
                or position.midi_number == live_midi_number
            )
        }

    def _apply_position_style(
        self,
        cell: ft.Container,
        position: FretboardPosition,
    ) -> None:
        is_target = position.midi_number == self._target_midi_number
        is_live = position.midi_number == self._live_midi_number
        is_highlighted = (
            position.pitch_class in self._highlighted_pitch_classes
        )

        if is_live:
            background = (
                ft.Colors.GREEN_700
                if self._live_is_acceptable
                else ft.Colors.RED_700
            )
            foreground = ft.Colors.WHITE
        elif is_target:
            background = ft.Colors.AMBER_600
            foreground = ft.Colors.BLACK
        elif is_highlighted:
            background = ft.Colors.CYAN_800
            foreground = ft.Colors.WHITE
        else:
            background = ft.Colors.with_opacity(0.10, ft.Colors.WHITE)
            foreground = ft.Colors.WHITE

        cell.bgcolor = background
        if isinstance(cell.content, ft.Text):
            cell.content.color = foreground

    @staticmethod
    def _cell(
        label: str,
        is_header: bool = False,
    ) -> ft.Container:
        if is_header:
            background = ft.Colors.BLUE_GREY_800
            foreground = ft.Colors.WHITE
        else:
            background = ft.Colors.with_opacity(0.10, ft.Colors.WHITE)
            foreground = ft.Colors.WHITE

        return ft.Container(
            content=ft.Text(
                label,
                size=9,
                weight=ft.FontWeight.BOLD if is_header else ft.FontWeight.NORMAL,
                color=foreground,
                text_align=ft.TextAlign.CENTER,
            ),
            width=34,
            height=32,
            alignment=ft.Alignment.CENTER,
            bgcolor=background,
            border=ft.Border.all(
                1,
                ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
            ),
            border_radius=5,
        )
