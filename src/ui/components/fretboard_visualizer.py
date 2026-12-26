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

from domain.fretboard_engine import FretboardEngine
from domain.instrument_definitions import InstrumentConfiguration


class FretboardVisualizer(ft.Container):
    """Display every configured string and fret with optional note highlights."""

    def __init__(
        self,
        configuration: InstrumentConfiguration,
        pitch_classes: set[int] | None = None,
        target_midi_number: int | None = None,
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

        engine = FretboardEngine(configuration)
        positions = engine.positions(start_fret, end_fret)
        position_lookup = {
            (position.string_number, position.fret): position
            for position in positions
        }
        highlighted_pcs = set(pitch_classes or ())
        if any(
            not isinstance(pc, int)
            or isinstance(pc, bool)
            or not 0 <= pc <= 11
            for pc in highlighted_pcs
        ):
            raise ValueError("Highlighted pitch classes must be from 0 to 11.")

        fret_columns: list[ft.Control] = [
            ft.Column(
                controls=[
                    self._cell("Fret", is_header=True),
                    *[
                        self._cell(
                            f"S{string.string_number}",
                            is_header=True,
                        )
                        for string in configuration.strings
                    ],
                ],
                spacing=3,
                tight=True,
            )
        ]

        for fret in range(start_fret, end_fret + 1):
            cells: list[ft.Control] = [
                self._cell(str(fret), is_header=True)
            ]
            for string in configuration.strings:
                position = position_lookup.get((string.string_number, fret))
                if position is None:
                    cells.append(ft.Container(width=48, height=34))
                    continue

                is_target = (
                    target_midi_number is not None
                    and position.midi_number == target_midi_number
                )
                is_highlighted = position.pitch_class in highlighted_pcs
                cells.append(
                    self._cell(
                        position.note_name,
                        is_target=is_target,
                        is_highlighted=is_highlighted,
                    )
                )
            fret_columns.append(
                ft.Column(controls=cells, spacing=3, tight=True)
            )

        super().__init__(
            content=ft.Row(
                controls=fret_columns,
                spacing=3,
                scroll=ft.ScrollMode.AUTO,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            padding=8,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.25, ft.Colors.WHITE)),
            border_radius=8,
        )

    @staticmethod
    def _cell(
        label: str,
        is_header: bool = False,
        is_target: bool = False,
        is_highlighted: bool = False,
    ) -> ft.Container:
        if is_header:
            background = ft.Colors.BLUE_GREY_800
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

        return ft.Container(
            content=ft.Text(
                label,
                size=11 if not is_header else 10,
                weight=ft.FontWeight.BOLD if is_header or is_target else ft.FontWeight.NORMAL,
                color=foreground,
                text_align=ft.TextAlign.CENTER,
            ),
            width=48,
            height=34,
            alignment=ft.Alignment.CENTER,
            bgcolor=background,
            border=ft.Border.all(
                1,
                ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
            ),
            border_radius=5,
        )
