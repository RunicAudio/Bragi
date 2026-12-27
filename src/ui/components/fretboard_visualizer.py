# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Render a realistic, instrument-aware fretboard using layered SVG artwork."""

import html
import math
from collections.abc import Callable

import flet as ft
import resvg_py

from domain.fretboard_engine import FretboardEngine, FretboardPosition
from domain.instrument_definitions import InstrumentConfiguration


class FretboardVisualizer(ft.Container):
    """Display a proportional fretboard with independently updated note markers."""

    WIDTH = 1180
    HEIGHT = 252
    LEFT = 48
    RIGHT = 88
    HEADSTOCK_WIDTH = 78
    NUT_WIDTH = 8
    TOP = 12
    BOTTOM = 12
    NECK_END = WIDTH - RIGHT
    NUT_X = LEFT + HEADSTOCK_WIDTH
    WOOD = "#49301f"
    TARGET = "#ffb300"
    LIVE_GOOD = "#22c55e"
    LIVE_BAD = "#ef4444"
    SCALE = "#06b6d4"
    ROOT = "#f5c451"
    BRAGI_INLAY_FRETS = (1, 3, 5, 7, 9)
    DOT_INLAY_FRETS = (12, 15, 17, 19, 21, 24)
    INLAY_FRETS = BRAGI_INLAY_FRETS + DOT_INLAY_FRETS
    INLAY_RUNES = (
        (
            "B",
            "Berkano",
            "ᛒ",
            "M 3 2 L 3 22 M 3 3 L 15 3 L 20 8 L 15 12 L 3 12 M 3 12 L 15 12 L 20 17 L 15 21 L 3 21",
        ),
        (
            "R",
            "Raidho",
            "ᚱ",
            "M 4 2 L 4 22 M 4 3 L 14 3 L 19 8 L 14 12 L 4 12 M 12 12 L 19 21",
        ),
        ("A", "Ansuz", "ᚨ", "M 4 2 L 4 22 M 4 8 L 18 2 M 4 14 L 18 8"),
        ("G", "Gebo", "ᚷ", "M 3 2 L 19 22 M 19 2 L 3 22"),
        ("I", "Isa", "ᛁ", "M 11 2 L 11 22"),
    )

    def __init__(
        self,
        configuration: InstrumentConfiguration,
        pitch_classes: set[int] | None = None,
        target_midi_number: int | None = None,
        live_midi_number: int | None = None,
        live_is_acceptable: bool | None = None,
        start_fret: int = 0,
        end_fret: int | None = None,
        display_width: int | None = None,
        target_string_number: int | None = None,
        on_note_selected: Callable[[int], None] | None = None,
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

        if display_width is not None and (
            not isinstance(display_width, int)
            or isinstance(display_width, bool)
            or display_width <= 0
        ):
            raise ValueError("display_width must be a positive integer or None.")

        self.configuration = configuration
        self.on_note_selected = on_note_selected
        self.start_fret = start_fret
        self.end_fret = end_fret
        self.display_width = display_width or self.WIDTH
        self.display_height = round(self.HEIGHT * self.display_width / self.WIDTH)
        self._strings = sorted(
            configuration.strings,
            key=lambda string: string.midi_number,
            reverse=True,
        )
        self._headstock_strings = [
            string for string in self._strings if string.start_fret == 0
        ]
        self._positions = FretboardEngine(configuration).positions(start_fret, end_fret)
        self._position_lookup = {
            (position.string_number, position.fret): position
            for position in self._positions
        }
        self._highlighted_pitch_classes: set[int] = set()
        self._root_pitch_class: int | None = None
        self._target_midi_number: int | None = None
        self._live_midi_number: int | None = None
        self._live_is_acceptable: bool | None = None
        self._target_string_number: int | None = None

        self._neck_svg = self._build_neck_svg()
        self._neck_image = ft.Image(
            src=resvg_py.svg_to_bytes(
                svg_string=self._neck_svg,
                width=self.WIDTH,
                height=self.HEIGHT,
            ),
            width=self.display_width,
            height=self.display_height,
            fit=ft.BoxFit.CONTAIN,
            anti_alias=True,
            semantics_label=f"{configuration.instrument_type.value} fretboard",
        )
        self._marker_image = ft.Image(
            src=self._build_marker_svg(),
            width=self.display_width,
            height=self.display_height,
            fit=ft.BoxFit.CONTAIN,
            anti_alias=True,
            semantics_label="Fretboard note targets and detected notes",
        )
        self._click_targets = self._build_click_targets()
        self._fretboard_stack = ft.Stack(
            controls=[self._neck_image, self._marker_image, *self._click_targets],
            width=self.display_width,
            height=self.display_height,
        )

        self._fretboard_viewer = ft.InteractiveViewer(
            content=self._fretboard_stack,
            pan_enabled=True,
            scale_enabled=True,
            trackpad_scroll_causes_scale=True,
            constrained=False,
            min_scale=1.0,
            max_scale=3.0,
            scale_factor=200,
            boundary_margin=100,
        )

        super().__init__(
            content=self._fretboard_viewer,
            width=self.display_width,
            height=self.display_height,
            alignment=ft.Alignment.CENTER,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )
        self.set_highlights(
            pitch_classes=pitch_classes,
            target_midi_number=target_midi_number,
            live_midi_number=live_midi_number,
            live_is_acceptable=live_is_acceptable,
            target_string_number=target_string_number,
        )

    def _build_click_targets(self) -> list[ft.Control]:
        """Create transparent selectable areas over each note position."""
        if self.on_note_selected is None:
            return []

        scale = self.display_width / self.WIDTH
        targets = []
        for position in self._positions:
            string_index = next(
                index
                for index, string in enumerate(self._strings)
                if string.string_number == position.string_number
            )
            x = (
                self.NUT_X - 11
                if position.fret == 0 and self.start_fret == 0
                else self._fret_center_x(position.fret) - 11
            )
            y = self._string_y(string_index) - 11
            targets.append(
                ft.Container(
                    left=x * scale,
                    top=y * scale,
                    width=22 * scale,
                    height=22 * scale,
                    bgcolor=ft.Colors.TRANSPARENT,
                    tooltip=position.note_name,
                    on_click=lambda e, midi=position.midi_number: (
                        self._select_note(midi)
                    ),
                )
            )
        return targets

    def _select_note(self, midi_number: int) -> None:
        """Notify the owning Study view that a fretboard note was selected."""
        if self.on_note_selected is not None:
            self.on_note_selected(midi_number)

    def _fret_x(self, fret: float) -> float:
        """Return the equal-tempered physical fret position on the neck."""
        nut_exit = self.NUT_X + self.NUT_WIDTH
        scale_length = self.NECK_END - nut_exit
        board_ratio = 1.0 - math.pow(2.0, -(self.end_fret + 1) / 12.0)
        fret_ratio = 1.0 - math.pow(2.0, -fret / 12.0)
        return nut_exit + scale_length * (fret_ratio / board_ratio)

    def _fret_center_x(self, fret: int) -> float:
        """Return the center of the numbered fret space (0 is the open space)."""
        if fret == 0:
            return (self._fret_x(0) + self._fret_x(1)) / 2

        return (self._fret_x(fret - 1) + self._fret_x(fret)) / 2

    def _string_y(self, index: float) -> float:
        """Distribute any supported string count evenly across the neck."""
        board_top = self.TOP
        board_bottom = self.HEIGHT - self.BOTTOM
        available_height = board_bottom - board_top
        # Place each string at the center of an equal-height lane. This gives
        # the top and bottom strings the same half-spacing edge margin.
        lane_height = available_height / len(self._strings)
        return board_top + lane_height * (index + 0.5)

    def _build_neck_svg(self) -> str:
        """Create the static wood, fret-wire, nut, string and inlay artwork."""
        width, height = self.WIDTH, self.HEIGHT
        body = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            """
            <defs>
              <linearGradient id="wood" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#68452c"/>
                <stop offset=".48" stop-color="#382319"/>
                <stop offset="1" stop-color="#573923"/>
              </linearGradient>
              <linearGradient id="wire" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stop-color="#4a4d50"/>
                <stop offset=".35" stop-color="#e1e4e5"/>
                <stop offset=".65" stop-color="#8d969a"/>
                <stop offset="1" stop-color="#30363a"/>
              </linearGradient>
              <linearGradient id="string" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#f8f8f3"/>
                <stop offset=".5" stop-color="#8e9698"/>
                <stop offset="1" stop-color="#e9e8df"/>
              </linearGradient>
            </defs>
            """,
            f'<rect x="0" y="0" width="{width}" height="{height}" rx="13" fill="#111820"/>',
            f'<rect x="{self.LEFT}" y="8" width="{self.NECK_END - self.LEFT + 12}" height="{height - 16}" rx="7" fill="url(#wood)" stroke="#17110d" stroke-width="5"/>',
            f'<text x="{self.NUT_X + 14}" y="24" font-family="Arial,sans-serif" font-size="10" font-weight="700" letter-spacing="1" fill="#e7d5b7" opacity=".88">{html.escape(self.configuration.instrument_type.value.upper())}  •  {html.escape(self.configuration.tuning_name.upper())}</text>',
        ]

        # Subtle grain lines keep the neck from looking like a flat brown box.
        for index in range(12):
            y = 17 + index * 19
            body.append(
                f'<path d="M {self.LEFT + 8} {y} '
                f'Q {width * 0.42} {y - 5 + (index % 3) * 4} {self.NECK_END + 3} {y + 2}" '
                'fill="none" stroke="#c18a58" stroke-opacity=".10" stroke-width="1"/>'
            )

        # A compact, curved six-in-line headstock silhouette leads into the
        # neck. Tuning posts sit on the headstock side of the nut.
        if self.start_fret == 0:
            body.append(
                f'<path d="M {self.LEFT + 4} 28 '
                f"Q {self.LEFT + 2} 18 {self.LEFT + 18} 18 "
                f"L {self.NUT_X - 18} 27 "
                f"Q {self.NUT_X - 7} 31 {self.NUT_X - 7} 43 "
                f"L {self.NUT_X - 7} {height - 43} "
                f"Q {self.NUT_X - 7} {height - 31} {self.NUT_X - 18} {height - 27} "
                f"L {self.LEFT + 18} {height - 18} "
                f'Q {self.LEFT + 2} {height - 18} {self.LEFT + 4} {height - 28} Z" '
                'fill="#68452c" stroke="#24170f" stroke-width="3"/>'
            )
            peg_count = len(self._headstock_strings)
            for peg_index, _headstock_string in enumerate(self._headstock_strings):
                peg_x = (
                    self.LEFT
                    + 15
                    + peg_index * ((self.HEADSTOCK_WIDTH - 34) / max(1, peg_count - 1))
                )
                peg_y = height - 34
                body.append(
                    f'<circle cx="{peg_x:.2f}" cy="{peg_y:.2f}" r="4.2" '
                    'fill="#c7cbd0" stroke="#41474c" stroke-width="1.5"/>'
                )

            body.append(
                f'<rect x="{self.NUT_X}" y="12" width="{self.NUT_WIDTH}" '
                f'height="{height - 24}" rx="2" fill="#eee6d1" '
                'stroke="#7d7669" stroke-width="1.2"/>'
            )

        # Fret wires are placed using the physical 12th-root-of-two spacing.
        for fret in range(max(1, self.start_fret), self.end_fret + 1):
            x = self._fret_x(fret)
            body.append(
                f'<rect x="{x - 1.5:.2f}" y="13" width="3" height="{height - 26}" fill="url(#wire)" opacity=".95"/>'
            )

        # BRAGI runes mark the first five positions; standard dots resume at fret 12.
        for fret in self.INLAY_FRETS:
            if not self.start_fret < fret <= self.end_fret:
                continue

            x = self._fret_center_x(fret)
            if fret in self.BRAGI_INLAY_FRETS:
                rune_letter, rune_name, rune_glyph, rune_path = self.INLAY_RUNES[
                    self.BRAGI_INLAY_FRETS.index(fret)
                ]
                y = self._string_y((len(self._strings) - 1) / 2)
                transform = f"translate({x - 11:.2f} {y - 12:.2f})"
                body.append(
                    f'<g data-role="bragi-inlay" data-fret="{fret}" '
                    f'data-rune="{rune_name}" data-letter="{rune_letter}" '
                    f'data-glyph="{rune_glyph}" transform="{transform}">'
                    f"<title>{rune_name} ({rune_glyph})</title>"
                    f'<path d="{rune_path}" fill="none" stroke="#24170f" '
                    'stroke-width="4.6" stroke-linecap="round" '
                    'stroke-linejoin="round" opacity=".9"/>'
                    f'<path d="{rune_path}" fill="none" stroke="#e6d3aa" '
                    'stroke-width="2.5" stroke-linecap="round" '
                    'stroke-linejoin="round"/>'
                    "</g>"
                )
                continue

            if fret == 12:
                ys = [
                    self._string_y(len(self._strings) * 0.25 - 0.5),
                    self._string_y(len(self._strings) * 0.75 - 0.5),
                ]
            else:
                ys = [self._string_y((len(self._strings) - 1) / 2)]

            for y in ys:
                body.append(
                    f'<circle data-role="standard-inlay" data-fret="{fret}" '
                    f'cx="{x:.2f}" cy="{y:.2f}" r="5.2" '
                    'fill="#e6d3aa" stroke="#24170f" stroke-width="1.5"/>'
                )

        # String order follows pitch from high to low; thicker low strings.
        highest = max(string.midi_number for string in self._strings)
        lowest = min(string.midi_number for string in self._strings)
        for index, string in enumerate(self._strings):
            y = self._string_y(index)
            thickness = (
                1.0 + (highest - string.midi_number) / max(1, highest - lowest) * 2.1
            )
            x_start = self._fret_x(max(self.start_fret, string.start_fret))
            if self.start_fret == 0 and string.start_fret == 0:
                peg_index = next(
                    index
                    for index, candidate in enumerate(self._headstock_strings)
                    if candidate.string_number == string.string_number
                )
                peg_count = len(self._headstock_strings)
                peg_x = (
                    self.LEFT
                    + 15
                    + peg_index * ((self.HEADSTOCK_WIDTH - 34) / max(1, peg_count - 1))
                )
                peg_y = self.HEIGHT - 34
                body.append(
                    f'<path d="M {peg_x:.2f} {peg_y:.2f} '
                    f"Q {self.NUT_X - 18:.2f} {y:.2f} "
                    f'L {self.NUT_X:.2f} {y:.2f}" '
                    f'stroke="url(#string)" stroke-width="{thickness:.2f}" '
                    'fill="none"/>'
                )
            body.append(
                f'<path d="M {x_start:.2f} {y + 1.4:.2f} L {self.NECK_END + 5} {y + 1.4:.2f}" stroke="#05080a" stroke-opacity=".45" stroke-width="{thickness + 1.4:.2f}" fill="none"/>'
            )
            body.append(
                f'<path data-role="fretboard-string" d="M {x_start:.2f} {y:.2f} L {self.NECK_END + 5} {y:.2f}" stroke="url(#string)" stroke-width="{thickness:.2f}" stroke-linecap="round" fill="none"/>'
            )
            label = html.escape(f"{string.string_number}  {string.note_name}")
            body.append(
                f'<text x="{width - 12}" y="{y + 3.5:.2f}" text-anchor="end" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#f1e5d0">{label}</text>'
            )

        # Small fret labels make physical positions easier to identify.
        labeled_frets = {1, 2, 3, 5, 7, 9, 12, 15, 17, 19, 21, self.end_fret}
        for fret in sorted(labeled_frets):
            if max(1, self.start_fret) <= fret <= self.end_fret:
                x = self._fret_center_x(fret)
                body.append(
                    f'<text x="{x:.2f}" y="12" text-anchor="middle" font-family="Arial,sans-serif" font-size="9" fill="#e7d5b7" opacity=".9">{fret}</text>'
                )

        body.append("</svg>")
        return "".join(body)

    def _marker_color(self, position: FretboardPosition) -> str | None:
        if position.midi_number == self._live_midi_number:
            return self.LIVE_GOOD if self._live_is_acceptable else self.LIVE_BAD
        if position.midi_number == self._target_midi_number:
            return self.TARGET
        if position.pitch_class == self._root_pitch_class:
            return self.ROOT
        if position.pitch_class in self._highlighted_pitch_classes:
            return self.SCALE
        return None

    def _build_marker_svg(self) -> str:
        """Build the transparent string-highlight and note-marker layer."""
        parts = [
            (
                f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{self.WIDTH}" height="{self.HEIGHT}" '
                f'viewBox="0 0 {self.WIDTH} {self.HEIGHT}">'
            )
        ]

        # Highlight the intended string without revealing the target fret.
        if self._target_string_number is not None:
            target_index = next(
                (
                    index
                    for index, string in enumerate(self._strings)
                    if string.string_number == self._target_string_number
                ),
                None,
            )

            if target_index is not None:
                string = self._strings[target_index]
                y = self._string_y(target_index)
                x_start = self._fret_x(max(self.start_fret, string.start_fret))

                parts.append(
                    f'<path d="M {x_start:.2f} {y:.2f} '
                    f'L {self.NECK_END + 5} {y:.2f}" '
                    f'stroke="{self.TARGET}" stroke-width="6" '
                    'stroke-linecap="round" opacity=".32"/>'
                )

                parts.append(
                    f'<path d="M {x_start:.2f} {y:.2f} '
                    f'L {self.NECK_END + 5} {y:.2f}" '
                    f'stroke="{self.TARGET}" stroke-width="3" '
                    'stroke-linecap="round" opacity=".95"/>'
                )

        for position in self._positions:
            color = self._marker_color(position)
            if color is None:
                continue

            string_index = next(
                index
                for index, string in enumerate(self._strings)
                if string.string_number == position.string_number
            )
            y = self._string_y(string_index)
            fret = position.fret

            radius = (
                13
                if position.midi_number
                in (
                    self._target_midi_number,
                    self._live_midi_number,
                )
                else 11
            )

            x = (
                self.NUT_X - radius
                if fret == 0 and self.start_fret == 0
                else self._fret_center_x(fret)
            )

            note = html.escape(position.note_name)

            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" '
                f'r="{radius}" fill="{color}" '
                'stroke="#101820" stroke-width="1.8" opacity=".97"/>'
                f'<text x="{x:.2f}" y="{y + 3.5:.2f}" '
                'text-anchor="middle" font-family="Arial,sans-serif" '
                'font-size="9" font-weight="700" '
                f'fill="#101820">{note}</text>'
            )

        parts.append("</svg>")
        return "".join(parts)

    def resize_to_width(self, width: int) -> bool:
        """Resize both fretboard layers while preserving their aspect ratio."""
        if not isinstance(width, int) or isinstance(width, bool) or width <= 0:
            raise ValueError("width must be a positive integer.")

        width = min(width, self.WIDTH)

        if width == self.display_width:
            return False

        height = round(self.HEIGHT * width / self.WIDTH)

        self.display_width = width
        self.display_height = height

        for control in (self._neck_image, self._marker_image):
            control.width = width
            control.height = height

        self._fretboard_stack.width = width
        self._fretboard_stack.height = height
        if self.on_note_selected is not None:
            self._click_targets = self._build_click_targets()
            self._fretboard_stack.controls = [
                self._neck_image,
                self._marker_image,
                *self._click_targets,
            ]

        self.width = width
        self.height = height

        parent = self
        is_mounted = False

        while parent is not None:
            if isinstance(parent, ft.Page):
                is_mounted = True
                break
            parent = parent.parent

        if is_mounted:
            self.update()

        return True

    def set_highlights(
        self,
        pitch_classes: set[int] | None = None,
        target_midi_number: int | None = None,
        live_midi_number: int | None = None,
        live_is_acceptable: bool | None = None,
        target_string_number: int | None = None,
        root_pitch_class: int | None = None,
    ) -> None:
        """Update the transparent marker layer without rebuilding the neck."""
        valid_string_numbers = {string.string_number for string in self._strings}

        if target_string_number is not None and (
            not isinstance(target_string_number, int)
            or isinstance(target_string_number, bool)
            or target_string_number not in valid_string_numbers
        ):
            raise ValueError(
                "target_string_number must identify a string on the active instrument."
            )

        highlighted_pcs = set(pitch_classes or ())
        if any(
            not isinstance(pc, int) or isinstance(pc, bool) or not 0 <= pc <= 11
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

        if root_pitch_class is not None and (
            not isinstance(root_pitch_class, int)
            or isinstance(root_pitch_class, bool)
            or not 0 <= root_pitch_class <= 11
        ):
            raise ValueError("root_pitch_class must be from 0 to 11.")

        if live_is_acceptable is not None and not isinstance(live_is_acceptable, bool):
            raise ValueError("live_is_acceptable must be a boolean or None.")

        self._target_string_number = target_string_number
        self._highlighted_pitch_classes = highlighted_pcs
        self._root_pitch_class = root_pitch_class
        self._target_midi_number = target_midi_number
        self._live_midi_number = live_midi_number
        self._live_is_acceptable = live_is_acceptable
        self._marker_image.src = self._build_marker_svg()
