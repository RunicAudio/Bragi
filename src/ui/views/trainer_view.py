# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Show practice targets and check notes played on the selected instrument."""

import random
import time

import flet as ft

from core.app_state import ActiveViewMode, AppState, TrainerSubMode
from domain.chord_definitions import (
    get_chord_pitch_classes,
    select_random_chord,
)
from domain.music_theory import CHROMATIC_SHARPS, MusicTheory
from domain.pitch_tolerance import is_trainer_note_acceptable
from domain.scale_definitions import ScaleDefinition, ScaleType
from dsp.audio_engine import AudioEngine
from ui.components.modals.filter_modal import FilterModal
from ui.components.modals.hint_modal import HintModal


class TrainerView(ft.Container):
    """Core practice trainer view handling note, strummed, and arpeggiated targets."""

    def __init__(self) -> None:
        super().__init__()
        self.expand = True
        self.padding = 24
        self.size_change_interval = 100
        self.on_size_change = self._on_size_change
        self._layout_scale = 1.0
        self._last_layout_size = (0.0, 0.0)
        self.app_state = AppState.get_instance()
        self.audio_engine = AudioEngine.get_instance()

        self.last_advance_time = 0.0
        self.in_tune_start_time: float = 0.0
        self._active_mode = self.app_state.trainer_mode
        self._instrument_configuration = self.app_state.instrument_configuration
        self._trainer_was_active = self.app_state.current_view == ActiveViewMode.TRAINER
        self._scale_sequence_midi: list[int] = []
        self._scale_step_index = 0
        self._scale_root_name = "C"
        self._scale_type = ScaleType.MAJOR
        if self.app_state.study_trainer_request:
            if self._active_mode == TrainerSubMode.SCALE_RECOGNITION:
                self._scale_root_name = self.app_state.study_root_note
                self._scale_type = ScaleType(self.app_state.study_material_quality)
                definition = ScaleDefinition(
                    self._scale_root_name,
                    self._scale_type,
                )
                self._scale_sequence_midi = definition.get_midi_sequence(
                    self.app_state.study_root_midi_number
                )
                self._scale_step_index = 0
            self.app_state.study_trainer_request = False
        elif self._active_mode == TrainerSubMode.SCALE_RECOGNITION:
            self._generate_scale_target()

        self.txt_mode = ft.Text(
            "", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.CYAN_400
        )
        self.btn_select_mode = ft.Button(
            content=ft.Text("Change Training Mode", size=16, no_wrap=True),
            icon=ft.Icons.TUNE,
            width=240,
            height=48,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.CYAN_800,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding.symmetric(horizontal=18, vertical=10),
            ),
            on_click=self._open_mode_selector,
        )
        self.txt_xp = ft.Text(
            f"XP: {self.app_state.user_profile.total_xp} (Lvl {self.app_state.user_profile.user_level})",
            size=19,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.GREEN_400,
        )
        self.txt_streak = ft.Text(
            f"Streak: {self.app_state.user_profile.current_streak}",
            size=19,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.AMBER_400,
        )
        self.txt_target = ft.Text(
            "",
            size=48,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
            text_align=ft.TextAlign.CENTER,
        )

        self.txt_subtitle = ft.Text(
            "",
            size=19,
            color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE),
            text_align=ft.TextAlign.CENTER,
        )

        self.txt_live_note = ft.Text(
            "--", size=19, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_400
        )

        self.btn_hint = ft.Button(
            content=ft.Text("💡 Hint & Theory", size=19),
            icon=ft.Icons.LIGHTBULB,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.AMBER_700,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
            on_click=self._open_hint_modal,
        )
        self.btn_skip = ft.Button(
            content=ft.Text("Skip Target", size=19),
            style=ft.ButtonStyle(
                color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
            on_click=lambda _: self._skip_target(),
        )

        self.content = self._build_layout()
        self._update_target_display()

        self.app_state.subscribe_view(self._on_view_changed)
        self.app_state.subscribe_pitch(self._on_pitch_changed)
        self.app_state.subscribe_gamification(self._on_gamification_changed)

    def _on_size_change(self, e: ft.LayoutSizeChangeEvent) -> None:
        """Scale the trainer controls to the space available in the view."""

        size = (e.width, e.height)
        if (
            min(size) <= 0
            or (
                abs(size[0] - self._last_layout_size[0]) < 2
                and abs(size[1] - self._last_layout_size[1]) < 2
            )
        ):
            return

        self._last_layout_size = size
        content_width = max(0.0, e.width - 2 * self.padding)
        content_height = max(0.0, e.height - 2 * self.padding)
        self._layout_scale = max(
            0.65,
            min(1.0, content_width / 900, content_height / 620),
        )
        self.padding = 24 if self._layout_scale >= 0.95 else 16
        self.content = self._build_layout()

        if self.page is not None:
            self.update()

    def _build_layout(self) -> ft.Control:
        scale = self._layout_scale
        target_size = 340 * scale
        font_size = max(32, 48 * scale)
        compact_spacing = max(12, 24 * scale)

        self.txt_target.size = font_size
        self.txt_subtitle.size = max(15, 19 * scale)
        self.txt_live_note.size = max(15, 19 * scale)
        self.txt_mode.size = max(13, 16 * scale)
        self.txt_xp.size = max(14, 19 * scale)
        self.txt_streak.size = max(14, 19 * scale)
        self.btn_select_mode.width = 280
        self.btn_select_mode.height = 48
        self.btn_hint.content.size = max(15, 19 * scale)
        self.btn_skip.content.size = max(15, 19 * scale)

        return ft.Column(
            controls=[
                # Keep training mode and player progress available.
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Container(
                                    content=self.txt_mode,
                                    width=280,
                                    alignment=ft.Alignment.CENTER,
                                ),
                                self.btn_select_mode,
                            ],
                            spacing=max(5, 8 * scale),
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            tight=True,
                        ),
                        ft.Row(
                            controls=[self.txt_xp, self.txt_streak],
                            spacing=max(8, 16 * scale),
                            wrap=True,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                    spacing=compact_spacing,
                    run_spacing=max(8, 12 * scale),
                    run_alignment=ft.MainAxisAlignment.CENTER,
                ),
                # Scale the target circle while preserving its proportions.
                ft.Container(
                    width=target_size,
                    height=target_size,
                    border=ft.Border.all(
                        max(2, 4 * scale),
                        ft.Colors.AMBER_400,
                    ),
                    border_radius=target_size / 2,
                    bgcolor=ft.Colors.with_opacity(0.55, "#282A36"),
                    alignment=ft.Alignment.CENTER,
                    padding=28 * scale,
                    content=ft.Column(
                        controls=[
                            self.txt_subtitle,
                            self.txt_target,
                            ft.Container(height=8 * scale),
                            ft.Row(
                                controls=[
                                    ft.Text(
                                        "Live Detected:",
                                        size=max(14, 19 * scale),
                                        color=ft.Colors.with_opacity(
                                            0.7, ft.Colors.WHITE
                                        ),
                                    ),
                                    self.txt_live_note,
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=max(4, 6 * scale),
                                wrap=True,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=max(6, 12 * scale),
                        tight=True,
                    ),
                ),
                # Allow action buttons to wrap on narrow windows.
                ft.Row(
                    controls=[self.btn_hint, self.btn_skip],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=max(8, 16 * scale),
                    wrap=True,
                    run_spacing=max(6, 10 * scale),
                    run_alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            spacing=compact_spacing,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
        )

    def _update_target_display(self) -> None:
        mode = self.app_state.trainer_mode
        self.txt_mode.value = f"MODE: {mode.value.replace('_', ' ')}"
        self.txt_streak.value = f"Streak: {self.app_state.user_profile.current_streak}"
        self.txt_xp.value = f"XP: {self.app_state.user_profile.total_xp} (Lvl {self.app_state.user_profile.user_level})"

        if mode == TrainerSubMode.SINGLE_NOTE:
            self.txt_subtitle.value = "PLAY TARGET NOTE"
            self.txt_target.value = self.app_state.target_note_name

        elif mode == TrainerSubMode.STRUMMED_CHORD:
            self.txt_target.value = self.app_state.target_chord_name
            self.txt_subtitle.value = "STRUM CHORD"

        elif mode == TrainerSubMode.SCALE_RECOGNITION:
            self.txt_target.value = self.app_state.target_scale_name
            self.txt_subtitle.value = (
                f"PLAY NOTE {self._scale_step_index + 1}/"
                f"{len(self._scale_sequence_midi)}: "
                f"{self.app_state.target_note_name}"
            )
        else:
            self.txt_target.value = self.app_state.target_chord_name
            self.txt_subtitle.value = "ARPEGGIATE CHORD"

    def _on_pitch_changed(self) -> None:
        if (
            self.page is not None
            and self.app_state.current_view == ActiveViewMode.TRAINER
        ):
            live = self.app_state.live_pitch
            self.txt_live_note.value = live.note_name
            mode = self.app_state.trainer_mode
            if mode in (
                TrainerSubMode.SINGLE_NOTE,
                TrainerSubMode.SCALE_RECOGNITION,
            ):
                is_acceptable = is_trainer_note_acceptable(
                    live, self.app_state.target_midi_number
                )
            elif mode == TrainerSubMode.STRUMMED_CHORD:
                active_pcs = self.audio_engine.get_active_strum_pcs()
                target_pcs = self.app_state.target_chord_pcs
                is_acceptable = bool(target_pcs and target_pcs.issubset(active_pcs))
            else:
                accumulated_pcs = self.audio_engine.get_accumulated_arpeggio_pcs()
                target_pcs = self.app_state.target_chord_pcs
                is_acceptable = bool(
                    target_pcs and target_pcs.issubset(accumulated_pcs)
                )
            self.txt_live_note.color = (
                ft.Colors.GREEN_400 if is_acceptable else ft.Colors.RED_400
            )
            self._evaluate_auto_advance()

            try:
                self.update()
            except Exception:
                pass

    def _evaluate_auto_advance(self) -> None:
        now = time.monotonic()
        mode = self.app_state.trainer_mode
        if (
            mode
            not in (
                TrainerSubMode.SINGLE_NOTE,
                TrainerSubMode.SCALE_RECOGNITION,
            )
            and (now - self.last_advance_time) < 0.5
        ):
            return

        matched = False

        if mode in (
            TrainerSubMode.SINGLE_NOTE,
            TrainerSubMode.SCALE_RECOGNITION,
        ):
            live = self.app_state.live_pitch
            if is_trainer_note_acceptable(
                live,
                self.app_state.target_midi_number,
            ):
                if self.in_tune_start_time == 0.0:
                    self.in_tune_start_time = now
                elif (
                    now - self.in_tune_start_time
                ) >= self.app_state.hold_duration_sec:
                    matched = True
            else:
                self.in_tune_start_time = 0.0

        elif mode == TrainerSubMode.STRUMMED_CHORD:
            # Use the chromagram to detect notes played together.
            strum_pcs = self.audio_engine.get_active_strum_pcs()
            target_pcs = self.app_state.target_chord_pcs
            if target_pcs and target_pcs.issubset(strum_pcs):
                matched = True

        elif mode == TrainerSubMode.ARPEGGIO_CHORD:
            # Combine detected notes over a 2.5-second window.
            acc_pcs = self.audio_engine.get_accumulated_arpeggio_pcs()
            target_pcs = self.app_state.target_chord_pcs
            if target_pcs and target_pcs.issubset(acc_pcs):
                matched = True

        if matched:
            self.last_advance_time = now
            self.in_tune_start_time = 0.0

            if mode == TrainerSubMode.SCALE_RECOGNITION:
                self._scale_step_index += 1
                if self._scale_step_index < len(self._scale_sequence_midi):
                    self.app_state.target_midi_number = self._scale_sequence_midi[
                        self._scale_step_index
                    ]
                    self.app_state.target_note_name = (
                        MusicTheory.midi_number_to_note_name(
                            self.app_state.target_midi_number
                        )
                    )
                    self.app_state.notify_view_changed()
                else:
                    self.app_state.record_attempt(
                        is_correct=True,
                        target_name=f"Scale: {self.app_state.target_scale_name}",
                    )
                    self.audio_engine.clear_arpeggio_buffer()
                    self._advance_target()
            else:
                target_name = (
                    self.app_state.target_note_name
                    if mode == TrainerSubMode.SINGLE_NOTE
                    else self.app_state.target_chord_name
                )
                self.app_state.record_attempt(is_correct=True, target_name=target_name)
                self.audio_engine.clear_arpeggio_buffer()
                self._advance_target()

    def _skip_target(self) -> None:
        mode = self.app_state.trainer_mode
        if mode == TrainerSubMode.SINGLE_NOTE:
            target_name = self.app_state.target_note_name
        elif mode == TrainerSubMode.SCALE_RECOGNITION:
            target_name = f"Scale: {self.app_state.target_scale_name}"
        else:
            target_name = self.app_state.target_chord_name
        self.app_state.record_attempt(is_correct=False, target_name=target_name)
        self.audio_engine.clear_arpeggio_buffer()
        self.last_advance_time = 0.0
        self._advance_target()

    def _generate_single_note_target(self) -> None:
        """Choose a valid note target from the active instrument configuration."""
        configuration = self.app_state.instrument_configuration
        selected_string = random.choice(configuration.strings)
        fret = random.randint(
            selected_string.start_fret,
            configuration.fret_count,
        )
        target_midi = selected_string.midi_number + (fret - selected_string.start_fret)
        self.app_state.target_midi_number = target_midi
        self.app_state.target_note_name = MusicTheory.midi_number_to_note_name(
            target_midi
        )
        self.app_state.target_string_num = selected_string.string_number

    def _generate_scale_target(self) -> None:
        """Create a one-octave ascending scale exercise in a playable register."""
        configuration = self.app_state.instrument_configuration
        minimum_midi = min(string.midi_number for string in configuration.strings)
        maximum_midi = max(
            string.midi_number + (configuration.fret_count - string.start_fret)
            for string in configuration.strings
        )
        root_min = max(48, minimum_midi)
        root_max = min(71, maximum_midi - 12)
        if root_max < root_min:
            root_min = minimum_midi
            root_max = maximum_midi - 12
        if root_max < root_min:
            raise ValueError(
                "The selected instrument does not have enough range "
                "for a one-octave scale exercise."
            )

        root_midi = random.randint(root_min, root_max)
        self._scale_root_name = CHROMATIC_SHARPS[root_midi % 12]
        self._scale_type = random.choice(list(ScaleType))
        definition = ScaleDefinition(self._scale_root_name, self._scale_type)
        self._scale_sequence_midi = definition.get_midi_sequence(root_midi)
        self._scale_step_index = 0
        self.app_state.target_scale_name = (
            f"{self._scale_root_name} {self._scale_type.value}"
        )
        self.app_state.target_midi_number = self._scale_sequence_midi[0]
        self.app_state.target_note_name = MusicTheory.midi_number_to_note_name(
            self.app_state.target_midi_number
        )

    def _advance_target(self) -> None:
        self._reset_recognition_timer()
        mode = self.app_state.trainer_mode
        if mode == TrainerSubMode.SINGLE_NOTE:
            self._generate_single_note_target()
        elif mode == TrainerSubMode.SCALE_RECOGNITION:
            self._generate_scale_target()
        else:
            previous_chord = self.app_state.target_chord_name

            new_chord = select_random_chord(previous_chord)

            root, quality = new_chord.split(" ", 1)
            pcs = set(get_chord_pitch_classes(root, quality))

            self.app_state.target_chord_name = new_chord
            self.app_state.target_chord_pcs = pcs

        self.app_state.notify_view_changed()

    def _reset_recognition_timer(self) -> None:
        """Clear held-note timing whenever the active target changes."""
        self.in_tune_start_time = 0.0

    def _open_mode_selector(self, e: ft.ControlEvent) -> None:
        """Open the existing trainer mode-selection dialog."""
        target_page = e.page or self.page

        if target_page is not None:
            target_page.show_dialog(FilterModal())

    def _open_hint_modal(self, e: ft.ControlEvent) -> None:
        modal = HintModal()
        target_page = e.page or self.page

        if target_page is not None:
            target_page.show_dialog(modal)

    def _on_gamification_changed(self) -> None:
        if self.page is not None:
            try:
                self._update_target_display()
                self.update()
            except Exception:
                pass

    def _on_view_changed(self) -> None:
        mode = self.app_state.trainer_mode
        configuration = self.app_state.instrument_configuration
        study_request = self.app_state.study_trainer_request
        if mode != self._active_mode:
            self._active_mode = mode
            self._reset_recognition_timer()
            self.last_advance_time = 0.0
            if not study_request:
                if mode == TrainerSubMode.SCALE_RECOGNITION:
                    self._generate_scale_target()
                elif mode == TrainerSubMode.SINGLE_NOTE:
                    self._generate_single_note_target()

        if study_request:
            if mode == TrainerSubMode.SCALE_RECOGNITION:
                self._scale_root_name = self.app_state.study_root_note
                self._scale_type = ScaleType(self.app_state.study_material_quality)
                definition = ScaleDefinition(
                    self._scale_root_name,
                    self._scale_type,
                )
                self._scale_sequence_midi = definition.get_midi_sequence(
                    self.app_state.study_root_midi_number
                )
                self._scale_step_index = 0
        if configuration is not self._instrument_configuration:
            self._instrument_configuration = configuration
            self._reset_recognition_timer()
            self.last_advance_time = 0.0
            if not study_request:
                if mode == TrainerSubMode.SINGLE_NOTE:
                    self._generate_single_note_target()
                elif mode == TrainerSubMode.SCALE_RECOGNITION:
                    self._generate_scale_target()

        if study_request:
            self.app_state.study_trainer_request = False

        trainer_is_active = self.app_state.current_view == ActiveViewMode.TRAINER
        if not trainer_is_active:
            self._reset_recognition_timer()
            self.last_advance_time = 0.0
            self.app_state.reset_target_timer()
            self._trainer_was_active = False
            return

        if not self._trainer_was_active:
            self._reset_recognition_timer()
            self.last_advance_time = 0.0
            self.app_state.reset_target_timer()
            self._trainer_was_active = True

        if self.page is not None:
            self._update_target_display()
            self.update()
