# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Render a responsive, interactive piano keyboard."""

from collections.abc import Callable

import flet as ft

from domain.keyboard_definitions import (
    KeyboardConfiguration,
    get_keyboard_keys,
)


class KeyboardVisualizer(ft.Container):
    """Display a keyboard with correctly layered white and black keys."""

    KEYBOARD_HEIGHT = 168
    BLACK_KEY_HEIGHT = 104
    MIN_WHITE_KEY_WIDTH = 13.0
    MAX_WHITE_KEY_WIDTH = 24.0

    def __init__(
        self,
        configuration: KeyboardConfiguration,
        on_note_selected: Callable[[int], None] | None = None,
        selected_midi_number: int | None = 60,
        display_width: float = 1000,
    ) -> None:
        self.configuration = configuration
        self.on_note_selected = on_note_selected
        self.selected_midi_number = selected_midi_number
        self.highlighted_pitch_classes: set[int] = set()
        self.root_pitch_class: int | None = None
        self.keys = get_keyboard_keys(configuration)
        self.white_key_count = sum(not key.is_black for key in self.keys)
        self.display_width = 0.0
        self.white_key_width = 0.0
        self.black_key_width = 0.0
        self.left_key_offset = 0.0
        self.keyboard_width = 0.0
        self.keyboard_height = float(self.KEYBOARD_HEIGHT)
        self.black_key_height = float(self.BLACK_KEY_HEIGHT)
        self.key_positions: dict[int, float] = {}
        self.key_controls: dict[int, ft.Container] = {}

        super().__init__()
        self.height = self.KEYBOARD_HEIGHT
        self.alignment = ft.Alignment.CENTER_LEFT
        self.resize_to_width(display_width)

    def resize_to_width(self, width: float) -> bool:
        """Resize the keys while preserving their musical proportions."""
        if not isinstance(width, (int, float)) or isinstance(width, bool) or width <= 0:
            raise ValueError("Keyboard display width must be a positive number.")

        resolved_width = float(width)
        white_key_width = max(
            self.MIN_WHITE_KEY_WIDTH,
            min(self.MAX_WHITE_KEY_WIDTH, resolved_width / self.white_key_count),
        )
        if abs(white_key_width - self.white_key_width) < 0.01:
            self.display_width = resolved_width
            return False

        self.display_width = resolved_width
        self.white_key_width = white_key_width
        scale = white_key_width / self.MAX_WHITE_KEY_WIDTH
        self.black_key_width = white_key_width * 0.62
        self.left_key_offset = (
            self.black_key_width / 2 if self.keys and self.keys[0].is_black else 0.0
        )
        self.keyboard_width = (
            self.white_key_count * white_key_width + self.left_key_offset
        )
        self.keyboard_height = self.KEYBOARD_HEIGHT * scale
        self.black_key_height = self.BLACK_KEY_HEIGHT * scale
        self.width = self.keyboard_width
        self.height = self.keyboard_height
        self.key_positions = {}
        self.key_controls = {}
        self.content = self._build_keyboard()

        if self._is_mounted():
            self.update()

        return True

    def set_configuration(self, configuration: KeyboardConfiguration) -> None:
        """Replace the displayed keyboard size and rebuild its keys."""
        if not isinstance(configuration, KeyboardConfiguration):
            raise TypeError("configuration must be a KeyboardConfiguration.")

        self.configuration = configuration
        self.keys = get_keyboard_keys(configuration)
        self.white_key_count = sum(not key.is_black for key in self.keys)
        self.white_key_width = 0.0
        self.resize_to_width(self.display_width or 1000)

    def set_selected_note(self, midi_number: int | None) -> None:
        """Highlight one key, or clear the current selection."""
        if midi_number is not None:
            if (
                not isinstance(midi_number, int)
                or isinstance(midi_number, bool)
                or not any(key.midi_number == midi_number for key in self.keys)
            ):
                raise ValueError("Selected MIDI note is outside this keyboard.")

        self.selected_midi_number = midi_number
        self.content = self._build_keyboard()

        if self._is_mounted():
            self.update()

    def set_highlighted_pitch_classes(
        self,
        pitch_classes: set[int],
        root_pitch_class: int | None = None,
    ) -> None:
        """Highlight scale/chord tones and distinguish their root note."""
        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or not 0 <= value <= 11
            for value in pitch_classes
        ):
            raise ValueError("Highlighted pitch classes must be from 0 to 11.")
        if root_pitch_class is not None and (
            not isinstance(root_pitch_class, int)
            or isinstance(root_pitch_class, bool)
            or not 0 <= root_pitch_class <= 11
        ):
            raise ValueError("Root pitch class must be from 0 to 11.")
        self.highlighted_pitch_classes = set(pitch_classes)
        self.root_pitch_class = root_pitch_class
        self.content = self._build_keyboard()
        if self._is_mounted():
            self.update()

    def _is_mounted(self) -> bool:
        """Return whether this control is attached to a Flet page."""
        parent = self
        while parent is not None:
            if isinstance(parent, ft.Page):
                return True
            parent = parent.parent
        return False

    def _build_keyboard(self) -> ft.Stack:
        """Build white keys first, then overlay the shorter black keys."""
        self.key_positions = {}
        self.key_controls = {}
        controls: list[ft.Control] = []

        for key in self.keys:
            if key.is_black:
                continue

            left = (
                key.white_key_index * self.white_key_width + self.left_key_offset
            )
            self.key_positions[key.midi_number] = left
            selected = key.midi_number == self.selected_midi_number
            is_root = key.midi_number % 12 == self.root_pitch_class
            is_highlighted = key.midi_number % 12 in self.highlighted_pitch_classes
            label = (
                ft.Text(
                    key.note_name,
                    size=max(8, min(10, self.white_key_width * 0.42)),
                    color=ft.Colors.BLUE_GREY_900,
                    weight=ft.FontWeight.BOLD,
                )
                if key.note_name.startswith("C")
                else None
            )
            control = ft.Container(
                left=left,
                top=0,
                width=self.white_key_width,
                height=self.keyboard_height,
                bgcolor=(
                    ft.Colors.AMBER_200
                    if is_root
                    else ft.Colors.CYAN_100
                    if selected
                    else ft.Colors.LIGHT_BLUE_100
                    if is_highlighted
                    else ft.Colors.WHITE
                ),
                border=ft.Border.all(1, ft.Colors.BLUE_GREY_500),
                alignment=ft.Alignment.BOTTOM_CENTER,
                padding=ft.Padding.only(bottom=7),
                content=label,
                tooltip=key.note_name,
                on_click=lambda e, midi=key.midi_number: self._select_note(midi),
            )
            self.key_controls[key.midi_number] = control
            controls.append(control)

        for key in self.keys:
            if not key.is_black:
                continue

            left = (
                (key.white_key_index + 1) * self.white_key_width
                - self.black_key_width / 2
                + self.left_key_offset
            )
            self.key_positions[key.midi_number] = left
            selected = key.midi_number == self.selected_midi_number
            is_root = key.midi_number % 12 == self.root_pitch_class
            is_highlighted = key.midi_number % 12 in self.highlighted_pitch_classes
            control = ft.Container(
                left=left,
                top=0,
                width=self.black_key_width,
                height=self.black_key_height,
                bgcolor=(
                    ft.Colors.AMBER_400
                    if selected or is_root
                    else ft.Colors.BLUE_GREY_400
                    if is_highlighted
                    else "#252535"
                ),
                border=ft.Border.all(1, "#101018"),
                border_radius=ft.BorderRadius.only(
                    bottom_left=4,
                    bottom_right=4,
                ),
                tooltip=key.note_name,
                on_click=lambda e, midi=key.midi_number: self._select_note(midi),
            )
            self.key_controls[key.midi_number] = control
            controls.append(control)

        return ft.Stack(
            width=self.keyboard_width,
            height=self.keyboard_height,
            controls=controls,
        )

    def _select_note(self, midi_number: int) -> None:
        """Update the selected key and notify the owning view."""
        self.set_selected_note(midi_number)
        if self.on_note_selected is not None:
            self.on_note_selected(midi_number)
