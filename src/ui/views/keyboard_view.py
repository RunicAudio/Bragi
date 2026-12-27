# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Provide a unified space for keyboard and fretboard exploration."""

import flet as ft

from core.app_state import ActiveViewMode, AppState
from domain.chord_definitions import ChordQuality, get_chord_pitch_classes
from domain.keyboard_definitions import get_keyboard_configuration
from domain.music_theory import CHROMATIC_SHARPS, MusicTheory
from domain.scale_definitions import ScaleType
from dsp.sample_player import SamplePlayer
from ui.components.fretboard_visualizer import FretboardVisualizer
from ui.components.keyboard_visualizer import KeyboardVisualizer


class KeyboardView(ft.Container):
    """Explore notes, scales, chords, and arpeggios across instruments."""

    def __init__(self) -> None:
        super().__init__()
        self.expand = True
        self.padding = 24
        self.size_change_interval = 100
        self.on_size_change = self._on_size_change
        self._last_display_width = 0.0

        self.app_state = AppState.get_instance()
        self.sample_player = SamplePlayer.get_shared_instance()
        self.configuration = get_keyboard_configuration(
            self.app_state.keyboard_key_count
        )
        self.selected_midi_number = self.app_state.study_root_midi_number
        self.selected_root_note = self.app_state.study_root_note
        self.selected_material_type = self.app_state.study_material_type
        self.selected_quality = self.app_state.study_material_quality

        self.txt_title = ft.Text(
            "Study",
            size=28,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
            text_align=ft.TextAlign.CENTER,
        )
        self.description = ft.Text(
            "Explore notes on a keyboard or fretboard, then take what you learn into Trainer.",
            size=16,
            color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE),
            text_align=ft.TextAlign.CENTER,
        )
        self.material_dropdown = ft.Dropdown(
            label="Study material",
            width=210,
            value=self.selected_material_type,
            options=[
                ft.DropdownOption(key=value, text=value)
                for value in ("Single Notes", "Scales", "Chords", "Arpeggios")
            ],
            on_select=self._on_material_type_changed,
        )
        self.root_dropdown = ft.Dropdown(
            label="Root note",
            width=130,
            value=self.selected_root_note,
            options=[
                ft.DropdownOption(key=note, text=note) for note in CHROMATIC_SHARPS
            ],
            on_select=self._on_study_selection_changed,
        )
        self.quality_dropdown = ft.Dropdown(
            label="Scale / chord type",
            width=210,
            value=self.selected_quality,
            options=self._quality_options(),
            visible=self.selected_material_type != "Single Notes",
            on_select=self._on_study_selection_changed,
        )
        self.btn_practice = ft.Button(
            content=ft.Text("Practice in Trainer"),
            icon=ft.Icons.PLAY_ARROW,
            width=190,
            height=42,
            on_click=self._practice_in_trainer,
        )

        self.range_text = ft.Text(
            self.configuration.name,
            size=15,
            color=ft.Colors.CYAN_200,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        self.selected_note_text = ft.Text(
            "C4",
            size=32,
            color=ft.Colors.WHITE,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        self.selected_note_details = ft.Text(
            "MIDI note 60 · Middle C",
            size=14,
            color=ft.Colors.with_opacity(0.8, ft.Colors.WHITE),
            text_align=ft.TextAlign.CENTER,
        )
        self.selection_panel = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "Study selection",
                        size=13,
                        color=ft.Colors.CYAN_200,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    self.selected_note_text,
                    self.selected_note_details,
                ],
                spacing=2,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=300,
            padding=ft.Padding.symmetric(horizontal=18, vertical=12),
            bgcolor=ft.Colors.with_opacity(0.8, "#282A36"),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.4, ft.Colors.CYAN_300)),
            border_radius=12,
        )
        self.selection_summary = ft.Column(
            controls=[self.range_text, self.selection_panel],
            width=300,
            spacing=8,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )

        self.study_mode_dropdown = ft.Dropdown(
            label="Study instrument",
            width=250,
            value=self.app_state.study_instrument_mode,
            options=[
                ft.DropdownOption(key="Keyboard", text="Keyboard"),
                ft.DropdownOption(key="Fretboard", text="Fretboard"),
            ],
            on_select=self._on_study_mode_changed,
        )
        self.fretboard_visualizer = FretboardVisualizer(
            configuration=self.app_state.instrument_configuration,
            pitch_classes={0},
            display_width=1000,
            on_note_selected=self._on_note_selected,
        )

        self.keyboard = KeyboardVisualizer(
            configuration=self.configuration,
            on_note_selected=self._on_note_selected,
            selected_midi_number=self.selected_midi_number,
            display_width=1000,
        )

        self.instrument_display = ft.Container(content=self.keyboard)
        if self.app_state.study_instrument_mode == "Fretboard":
            self.instrument_display.content = self.fretboard_visualizer
        self._update_instrument_designation(self.app_state.study_instrument_mode)
        self._refresh_study_material()
        self.content = self._build_layout()
        self.app_state.subscribe_view(self._on_app_state_changed)

    def _build_layout(self) -> ft.Control:
        """Arrange the selector, selected-note summary, and keyboard."""
        return ft.Column(
            controls=[
                ft.Column(
                    controls=[self.txt_title, self.description],
                    spacing=6,
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[
                        ft.Container(
                            content=ft.Row(
                                controls=[
                                    self.study_mode_dropdown,
                                    self.material_dropdown,
                                    self.root_dropdown,
                                    self.quality_dropdown,
                                ],
                                spacing=18,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                wrap=True,
                            ),
                        ),
                        self.selection_summary,
                    ],
                    spacing=24,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                ),
                ft.Row(
                    controls=[
                        ft.Text(
                            "Instrument",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        )
                    ],
                    width=float("inf"),
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[self.instrument_display],
                    width=float("inf"),
                    alignment=ft.MainAxisAlignment.CENTER,
                    scroll=ft.ScrollMode.AUTO,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
                ft.Row(
                    controls=[self.btn_practice],
                    width=float("inf"),
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    "Choose a study material and root note to highlight its "
                    "positions. Select notes directly on the instrument. The "
                    "keyboard scrolls horizontally; the fretboard supports zoom and pan.",
                    size=13,
                    color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE),
                ),
            ],
            spacing=18,
            alignment=ft.MainAxisAlignment.START,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            scroll=ft.ScrollMode.AUTO,
        )

    def _quality_options(self) -> list[ft.DropdownOption]:
        """Return the theory options for the selected Study material."""
        values = (
            [item.value for item in ScaleType]
            if self.selected_material_type == "Scales"
            else [item.value for item in ChordQuality]
        )
        return [ft.DropdownOption(key=value, text=value) for value in values]

    def _on_material_type_changed(self, e: ft.ControlEvent) -> None:
        self.selected_material_type = e.control.value
        self.selected_quality = "Major"
        self.quality_dropdown.visible = self.selected_material_type != "Single Notes"
        self.quality_dropdown.options = self._quality_options()
        self.quality_dropdown.value = self.selected_quality
        self._refresh_study_material()
        self.update()

    def _on_study_selection_changed(self, e: ft.ControlEvent) -> None:
        self.selected_root_note = self.root_dropdown.value
        self.selected_quality = self.quality_dropdown.value
        self._refresh_study_material()
        self.update()

    def _refresh_study_material(self, preserve_selected_note: bool = False) -> None:
        """Calculate the selected theory material and highlight its notes."""
        root_pc = CHROMATIC_SHARPS.index(self.selected_root_note)
        if self.selected_material_type == "Single Notes":
            pitch_classes = {root_pc}
        elif self.selected_material_type == "Scales":
            from domain.scale_definitions import ScaleDefinition

            pitch_classes = ScaleDefinition(
                self.selected_root_note,
                ScaleType(self.selected_quality),
            ).pitch_classes
        else:
            pitch_classes = set(
                get_chord_pitch_classes(
                    self.selected_root_note,
                    self.selected_quality,
                )
            )
        if self.app_state.study_instrument_mode == "Fretboard":
            instrument = self.app_state.instrument_configuration
            lowest_midi = min(string.midi_number for string in instrument.strings)
            highest_midi = max(
                string.midi_number + instrument.fret_count - string.start_fret
                for string in instrument.strings
            )
            if self.selected_material_type == "Scales":
                highest_midi -= 12
        else:
            lowest_midi = self.configuration.lowest_midi_number
            highest_midi = self.configuration.highest_midi_number
        if self.selected_material_type == "Scales":
            highest_midi -= 12
        key_range = range(lowest_midi, highest_midi + 1)
        matching_notes = [midi for midi in key_range if midi % 12 == root_pc]
        if not matching_notes:
            self.btn_practice.disabled = True
            self.keyboard.set_highlighted_pitch_classes(set(pitch_classes), root_pc)
            if self.app_state.study_instrument_mode == "Fretboard":
                self.fretboard_visualizer.set_highlights(
                    pitch_classes=set(pitch_classes),
                    root_pitch_class=root_pc,
                )
            self.selected_note_text.value = self.selected_root_note
            self.selected_note_details.value = (
                "No playable root note or octave is available on this configuration."
            )
            return

        self.btn_practice.disabled = False
        if (
            not preserve_selected_note
            or self.selected_midi_number not in matching_notes
        ):
            self.selected_midi_number = min(
                matching_notes,
                key=lambda midi: abs(midi - 60),
            )
        self.app_state.set_study_material(
            self.selected_material_type,
            self.selected_root_note,
            self.selected_quality,
            set(pitch_classes),
            self.selected_midi_number,
        )
        if (
            self.configuration.lowest_midi_number
            <= self.selected_midi_number
            <= self.configuration.highest_midi_number
        ):
            self.keyboard.set_selected_note(self.selected_midi_number)
        self.keyboard.set_highlighted_pitch_classes(set(pitch_classes), root_pc)
        if self.app_state.study_instrument_mode == "Fretboard":
            self.fretboard_visualizer.set_highlights(
                pitch_classes=set(pitch_classes),
                target_midi_number=(
                    self.selected_midi_number
                    if self.selected_material_type == "Single Notes"
                    else None
                ),
                root_pitch_class=root_pc,
            )
        if self.selected_material_type == "Single Notes":
            self.selected_note_text.value = MusicTheory.midi_number_to_note_name(
                self.selected_midi_number
            )
            descriptor = " · Middle C" if self.selected_midi_number == 60 else ""
            self.selected_note_details.value = (
                f"MIDI note {self.selected_midi_number}{descriptor}"
            )
        else:
            self.selected_note_text.value = (
                f"{self.selected_root_note} {self.selected_quality}"
            )
            self.selected_note_details.value = (
                f"{self.selected_material_type} · {len(pitch_classes)} distinct notes"
            )

    def _practice_in_trainer(self, e: ft.ControlEvent) -> None:
        """Send the selected Study material to Bragi's existing Trainer."""
        self.app_state.prepare_trainer_from_study()

    def _on_size_change(self, e: ft.LayoutSizeChangeEvent) -> None:
        """Fit the keyboard to the available width while preserving key shape."""
        available_width = max(280.0, e.width - 2 * self.padding - 8)
        if abs(available_width - self._last_display_width) < 2:
            return

        self._last_display_width = available_width
        if self.app_state.study_instrument_mode == "Keyboard":
            self.keyboard.resize_to_width(available_width)
        elif self.fretboard_visualizer is not None:
            self.fretboard_visualizer.resize_to_width(int(available_width))

    def _on_study_mode_changed(self, e: ft.ControlEvent) -> None:
        """Switch the Study view between keyboard and fretboard exploration."""
        self.app_state.set_study_instrument_mode(e.control.value)

    def _on_app_state_changed(self) -> None:
        """Refresh Study when its shared instrument configuration changes."""
        if self.app_state.current_view != ActiveViewMode.STUDY:
            return
        self._apply_study_mode(self.app_state.study_instrument_mode)
        if self._is_mounted():
            self.update()

    def _apply_study_mode(self, mode: str) -> None:
        """Apply the selected instrument and its latest shared configuration."""
        self.study_mode_dropdown.value = mode
        self.quality_dropdown.visible = self.selected_material_type != "Single Notes"
        if mode == "Keyboard":
            self.configuration = get_keyboard_configuration(
                self.app_state.keyboard_key_count
            )
            self.keyboard.set_configuration(self.configuration)
            self.selected_midi_number = min(
                max(
                    self.selected_midi_number,
                    self.configuration.lowest_midi_number,
                ),
                self.configuration.highest_midi_number,
            )
            self._refresh_study_material()
            self.keyboard.set_selected_note(self.selected_midi_number)
            self.keyboard.set_highlighted_pitch_classes(
                self.app_state.study_pitch_classes,
                CHROMATIC_SHARPS.index(self.selected_root_note),
            )
            self.instrument_display.content = self.keyboard
        else:
            configuration = self.app_state.instrument_configuration
            self.fretboard_visualizer = FretboardVisualizer(
                configuration=configuration,
                pitch_classes=self.app_state.study_pitch_classes,
                display_width=max(600, int(self._last_display_width or 1000)),
                on_note_selected=self._on_note_selected,
            )
            self._refresh_study_material()
            self.instrument_display.content = self.fretboard_visualizer
        self._update_instrument_designation(mode)

    def _update_instrument_designation(self, mode: str) -> None:
        """Show the active keyboard or fretboard configuration above the selection."""
        if mode == "Keyboard":
            self.range_text.value = self.configuration.name
            return

        configuration = self.app_state.instrument_configuration
        self.range_text.value = (
            f"{configuration.instrument_type.value} · "
            f"{configuration.string_count} strings · {configuration.tuning_name}"
        )

    def _on_note_selected(self, midi_number: int) -> None:
        """Play and select the exact note clicked on the instrument."""
        self.sample_player.play_midi_note(
            midi_number,
            duration_sec=1.2,
        )
        self.selected_midi_number = midi_number
        self.selected_root_note = CHROMATIC_SHARPS[midi_number % 12]
        self.root_dropdown.value = self.selected_root_note
        self._refresh_study_material(preserve_selected_note=True)
        if self._is_mounted():
            self.update()

    def _is_mounted(self) -> bool:
        """Return whether this view is attached to a Flet page."""
        parent = self
        while parent is not None:
            if isinstance(parent, ft.Page):
                return True
            parent = parent.parent
        return False

    def _update_selected_note(self) -> None:
        """Show the selected note and its MIDI number."""
        note_name = MusicTheory.midi_number_to_note_name(self.selected_midi_number)
        self.selected_note_text.value = note_name
        descriptor = " · Middle C" if self.selected_midi_number == 60 else ""
        self.selected_note_details.value = (
            f"MIDI note {self.selected_midi_number}{descriptor}"
        )
