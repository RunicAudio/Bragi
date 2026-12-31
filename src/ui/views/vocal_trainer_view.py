# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Present Vocal Trainer curriculum, guided exercises, and live assessment feedback."""

import logging
import math
import time

import flet as ft

from core.app_state import ActiveViewMode, AppState
from core.persistence_ports import VocalTrainingPersistencePort

from core.vocal_exercise_controller import (
    VocalExerciseController,
    VocalExerciseState,
)
from domain.music_theory import MusicTheory
from domain.vocal_progression import PASSING_SCORE, TESTING_ACCESS_ENABLED
from domain.vocal_reference import (
    VocalRangePreset,
    VocalReferenceGenerator,
    VocalScaleDirection,
    VocalScaleLength,
    VocalScaleType,
    vocal_range_for_preset,
)
from domain.vocal_training import (
    EXERCISE_CATALOGUE,
    VocalExerciseType,
    VocalistLevel,
    get_curriculum,
)
from dsp.audio_engine import AudioEngine
from domain.vocal_analysis_data import VocalPitchAnalysis

logger = logging.getLogger("bragi.ui")


_EXERCISE_INSTRUCTIONS = {
    VocalExerciseType.PITCH_MATCHING: {
        "task": "Listen to the reference note, then sing the same pitch when recording begins.",
        "listen": "Compare your voice with the reference. Notice whether your note sounds higher or lower.",
        "focus": "Approach the pitch gently and make small adjustments. Aim for a clear, centred note rather than volume.",
    },
    VocalExerciseType.SUSTAINED_NOTE: {
        "task": "Match the reference note and hold it steadily for the exercise.",
        "listen": "Listen for pitch drift, wavering, and changes in tone as you sustain the note.",
        "focus": "Use a comfortable breath and steady airflow. Keep the throat relaxed; do not force the note.",
    },
    VocalExerciseType.TWO_PITCH_MATCHING: {
        "task": "Listen to both reference notes, then sing the two pitches in the same order.",
        "listen": "Hear the direction and size of the movement between the first and second note.",
        "focus": "Keep the notes distinct. Move to the second pitch accurately instead of sliding through it.",
    },
    VocalExerciseType.SCALE_SINGING: {
        "task": "Sing each note in the displayed scale, following the selected type, length, and direction.",
        "listen": "Listen for the stepwise movement between notes and the arrival at the final note.",
        "focus": "Keep each note clear and connected. Maintain an even pace and avoid rushing larger pitch changes.",
    },
}


class VocalTrainerView(ft.Container):
    """Show the vocalist curriculum and run Freshman exercises on shared audio."""

    def __init__(
        self,
        app_state: AppState | None = None,
        persistence_port: VocalTrainingPersistencePort | None = None,
    ) -> None:
        super().__init__()
        self.expand = True
        self.padding = 14
        self.app_state = app_state or AppState.get_instance()
        self.persistence = persistence_port or self.app_state.db
        self.player_id = self.app_state.active_player_id
        self.selected_level = VocalistLevel.FRESHMAN
        self.selected_voice_preset = VocalRangePreset.MALE
        self.unlocked_level = (
            VocalistLevel.SENIOR if TESTING_ACCESS_ENABLED else VocalistLevel.FRESHMAN
        )
        self._saved_exercise_scores: dict[VocalExerciseType, float] = {}
        self.selected_exercise: VocalExerciseType | None = None
        self._last_live_update = 0.0
        self._recording_started_at: float | None = None
        self._active_target_midi_notes: tuple[int, ...] = ()
        self._progress_refresh_pending = False
        self._load_saved_progress()

        self.status_text = ft.Text(
            "Choose an exercise to hear its reference and begin recording.",
            color=ft.Colors.WHITE_70,
        )
        self.target_text = ft.Text("Target MIDI notes: —", color=ft.Colors.WHITE_70)
        self.live_note = ft.Text(
            "—",
            size=34,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.CYAN_300,
        )
        self.live_details = ft.Text(
            "Waiting for vocal input",
            color=ft.Colors.WHITE_70,
        )
        self.target_pitch_text = ft.Text(
            "Target: —",
            size=18,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.AMBER_300,
        )
        self.pitch_direction_text = ft.Text(
            "Sing to see live pitch accuracy",
            size=12,
            color=ft.Colors.WHITE_70,
        )
        self.pitch_meter = ft.ProgressBar(
            value=0.5,
            bar_height=10,
            color=ft.Colors.CYAN_300,
            bgcolor=ft.Colors.WHITE_24,
        )
        self.exercise_timer = ft.Text(
            "00:00",
            size=22,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.AMBER_300,
        )
        self.score_text = ft.Text(
            "No completed exercises yet.",
            color=ft.Colors.WHITE_70,
        )
        self.assessment_text = ft.Text("", color=ft.Colors.AMBER_300)
        self.exercise_buttons: dict[VocalExerciseType, ft.Button] = {}
        self.exercise_score_labels: dict[VocalExerciseType, ft.Text] = {}
        self.selected_scale_type = VocalScaleType.MAJOR
        self.selected_scale_length = VocalScaleLength.FIVE_NOTE
        self.selected_scale_direction = VocalScaleDirection.ASCENDING
        self.instruction_title = ft.Text(
            "Choose an exercise",
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.CYAN_300,
        )
        self.instruction_task = ft.Text(
            "Select an exercise above to see what to do.",
            color=ft.Colors.WHITE_70,
        )
        self.instruction_listen = ft.Text("", color=ft.Colors.WHITE_70)
        self.instruction_focus = ft.Text("", color=ft.Colors.WHITE_70)
        self.instruction_panel = ft.Container(
            padding=12,
            border=ft.Border.all(1, ft.Colors.CYAN_900),
            border_radius=10,
            bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.CYAN_700),
            content=ft.Column(
                controls=[
                    self.instruction_title,
                    self.instruction_task,
                    self.instruction_listen,
                    self.instruction_focus,
                ],
                spacing=6,
                tight=True,
            ),
        )

        self.level_selector = ft.Row(
            controls=self._build_level_cards(),
            spacing=12,
            wrap=True,
            alignment=ft.MainAxisAlignment.CENTER,
        )
        self.curriculum_content = self._build_curriculum_content()
        self.exercise_workspace = self._build_exercise_workspace()
        self.exercise_workspace.visible = True

        self.controller = VocalExerciseController(
            audio_engine=AudioEngine.get_instance(),
            reference_generator=VocalReferenceGenerator(
                vocal_range=vocal_range_for_preset(self.selected_voice_preset)
            ),
            level=self.selected_level,
            unlocked_level=self.unlocked_level,
            on_state_change=self._handle_state_change,
            on_analysis=self._handle_analysis,
            callback_dispatcher=self._dispatch_to_ui,
        )
        self.controller.exercise_scores.update(
            {
                (self.selected_level, exercise): score
                for exercise, score in self._saved_exercise_scores.items()
            }
        )
        self._refresh_exercise_scores()
        self.app_state.subscribe_view(self._handle_app_state_change)

        self.content = ft.Column(
            controls=[
                ft.Text(
                    "Vocal Trainer",
                    size=30,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.WHITE,
                ),
                self.level_selector,
                self.curriculum_content,
                self.exercise_workspace,
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _load_saved_progress(self) -> None:
        """Restore the active player's saved level and best exercise scores."""
        self.selected_level = VocalistLevel.FRESHMAN
        self.unlocked_level = VocalistLevel.FRESHMAN
        self._saved_exercise_scores = {}
        try:
            progress = self.persistence.get_vocal_training_progress(
                player_id=self.player_id
            )
            unlocked = VocalistLevel(progress["unlocked_level"])
            selected = VocalistLevel(progress["current_level"])
            if selected > unlocked and not TESTING_ACCESS_ENABLED:
                selected = unlocked
            self.unlocked_level = (
                VocalistLevel.SENIOR if TESTING_ACCESS_ENABLED else unlocked
            )
            self.selected_level = selected
            self._saved_exercise_scores = self.persistence.get_vocal_best_scores(
                level=selected,
                player_id=self.player_id,
            )
        except (KeyError, TypeError, ValueError):
            logger.exception(
                "Saved Vocal Trainer progress is invalid for player %s.",
                self.player_id,
            )
        except Exception:
            logger.exception(
                "Could not load Vocal Trainer progress for player %s.",
                self.player_id,
            )

    def _restore_controller_progress(self) -> None:
        """Synchronize the idle exercise controller with the saved player state."""
        self.controller.level = self.selected_level
        self.controller.unlocked_level = self.unlocked_level
        self.controller.session.level = self.selected_level
        self.controller.session.unlocked_level = self.unlocked_level
        self.controller.exercise_scores = {
            (self.selected_level, exercise): score
            for exercise, score in self._saved_exercise_scores.items()
        }

    def _reload_active_player_progress(self) -> None:
        """Reload the current player's saved Vocal Trainer state and presentation."""
        self.player_id = self.app_state.active_player_id
        self._load_saved_progress()
        self._restore_controller_progress()
        self.level_selector.controls = self._build_level_cards()
        self.curriculum_content = self._build_curriculum_content()
        self.content.controls[2] = self.curriculum_content
        self.exercise_workspace = self._build_exercise_workspace()
        self.content.controls[3] = self.exercise_workspace
        self._refresh_exercise_scores()
        self.status_text.value = "Progress refreshed for the active player."
        self.target_text.value = "Target MIDI notes: —"
        self.live_note.value = "—"
        self.live_details.value = "Waiting for vocal input"
        self._recording_started_at = None
        self.exercise_timer.value = "00:00"
        self.score_text.value = "No completed exercises yet."
        self.assessment_text.value = ""

    def _handle_app_state_change(self) -> None:
        """Refresh progression after an active-player change or progress reset."""
        if self.app_state.current_view != ActiveViewMode.VOCAL_TRAINER:
            return

        if self.controller.state in (
            VocalExerciseState.PLAYING_REFERENCE,
            VocalExerciseState.RECORDING,
        ):
            self._progress_refresh_pending = True
            return

        self._progress_refresh_pending = False
        self._reload_active_player_progress()
        self._safe_update()

    def _apply_pending_progress_refresh(self) -> None:
        """Apply deferred player changes after the current exercise has ended."""
        if not self._progress_refresh_pending:
            return
        if self.controller.state in (
            VocalExerciseState.PLAYING_REFERENCE,
            VocalExerciseState.RECORDING,
        ):
            return

        self._progress_refresh_pending = False
        self._reload_active_player_progress()

    def _dispatch_to_ui(self, callback) -> None:
        """Schedule worker callbacks on Flet's page event loop."""
        try:
            page = self.page
        except RuntimeError:
            page = None
        if page is None:
            return
        page.run_task(self._run_ui_callback, callback)

    async def _run_ui_callback(self, callback) -> None:
        callback()

    def _build_level_cards(self) -> list[ft.Control]:
        """Build level cards using earned progression or temporary test access."""
        cards = []
        for level in VocalistLevel:
            curriculum = get_curriculum(level)
            is_unlocked = level <= self.unlocked_level
            is_selected = level == self.selected_level
            status = "AVAILABLE" if is_unlocked else "LOCKED"
            cards.append(
                ft.Container(
                    width=170,
                    padding=9,
                    border=ft.Border.all(
                        2 if is_selected else 1,
                        ft.Colors.CYAN_400 if is_selected else ft.Colors.WHITE_24,
                    ),
                    border_radius=12,
                    bgcolor=(
                        ft.Colors.with_opacity(0.16, ft.Colors.CYAN_700)
                        if is_selected
                        else ft.Colors.with_opacity(0.08, ft.Colors.BLACK)
                    ),
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                curriculum.title,
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=(
                                    ft.Colors.WHITE
                                    if is_unlocked
                                    else ft.Colors.GREY_500
                                ),
                            ),
                            ft.Text(
                                status,
                                size=11,
                                weight=ft.FontWeight.BOLD,
                                color=(
                                    ft.Colors.GREEN_300
                                    if is_unlocked
                                    else ft.Colors.GREY_500
                                ),
                            ),
                            ft.Button(
                                content=ft.Text(
                                    "Open Level"
                                    if is_unlocked
                                    else "Complete Previous Level"
                                ),
                                disabled=not is_unlocked,
                                on_click=lambda _, selected=level: self._select_level(
                                    selected
                                ),
                            ),
                        ],
                        spacing=8,
                    ),
                )
            )
        return cards

    def _build_curriculum_content(self) -> ft.Container:
        """Show the selected level overview and assessment requirement in one card."""
        curriculum = get_curriculum(self.selected_level)
        return ft.Container(
            width=760,
            padding=ft.Padding.symmetric(horizontal=18, vertical=14),
            border=ft.Border.all(1, ft.Colors.CYAN_900),
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.10, ft.Colors.CYAN_700),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                controls=[
                    ft.Text(
                        curriculum.title,
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.CYAN_300,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Develop pitch accuracy, vocal control, and musical flexibility.",
                        size=14,
                        color=ft.Colors.WHITE_70,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        curriculum.objective,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        f"Level assessment: {PASSING_SCORE:.0f}% overall required to advance.",
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.AMBER_300,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Complete every exercise to qualify for advancement.",
                        size=11,
                        color=ft.Colors.WHITE_70,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                spacing=6,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def _build_exercise_navigation(self) -> ft.Stack:
        """Build equally spaced exercise selectors around the microphone hub."""
        exercises = get_curriculum(self.selected_level).required_exercises
        exercise_count = max(1, len(exercises))
        button_size = 64
        radius = max(
            112,
            (button_size + 10) / (2 * math.sin(math.pi / exercise_count)),
        )
        button_size = min(
            92,
            max(
                64,
                2 * radius * math.sin(math.pi / exercise_count) - 10,
            ),
        )
        size = max(
            320,
            math.ceil(2 * (radius + button_size / 2 + 12)),
        )
        center = size / 2
        button_scale = button_size / 92
        icons = {
            VocalExerciseType.PITCH_MATCHING: ft.Icons.MUSIC_NOTE,
            VocalExerciseType.SUSTAINED_NOTE: ft.Icons.TUNE,
            VocalExerciseType.TWO_PITCH_MATCHING: ft.Icons.HEADPHONES,
            VocalExerciseType.SCALE_SINGING: ft.Icons.BAR_CHART,
        }
        ring_size = size - 24
        controls: list[ft.Control] = [
            ft.Container(
                left=12,
                top=12,
                width=ring_size,
                height=ring_size,
                border=ft.Border.all(2, ft.Colors.AMBER_400),
                border_radius=ring_size / 2,
                bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
            )
        ]
        self.exercise_buttons = {}
        self.exercise_score_labels = {}
        for index, exercise in enumerate(exercises):
            angle = -90 + (360 * index / max(1, len(exercises)))
            definition = EXERCISE_CATALOGUE[exercise]
            radians = math.radians(angle)
            left = center + radius * math.cos(radians) - button_size / 2
            top = center + radius * math.sin(radians) - button_size / 2
            score_label = ft.Text(
                "Not completed",
                size=max(6, 9 * button_scale),
                color=ft.Colors.WHITE_70,
                text_align=ft.TextAlign.CENTER,
            )
            self.exercise_score_labels[exercise] = score_label
            button = ft.Button(
                width=button_size,
                height=button_size,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=button_size / 2),
                    padding=8,
                    bgcolor=(
                        ft.Colors.with_opacity(0.24, ft.Colors.CYAN_700)
                        if exercise == self.selected_exercise
                        else "#343449"
                    ),
                    color=ft.Colors.WHITE,
                    side=ft.BorderSide(
                        3 if exercise == self.selected_exercise else 1,
                        ft.Colors.CYAN_300
                        if exercise == self.selected_exercise
                        else ft.Colors.AMBER_400,
                    ),
                ),
                on_click=lambda _, selected=exercise: self._select_exercise(selected),
                content=ft.Column(
                    controls=[
                        ft.Icon(
                            icons.get(exercise, ft.Icons.MUSIC_NOTE),
                            size=max(16, 24 * button_scale),
                            color=ft.Colors.CYAN_300,
                        ),
                        ft.Text(
                            definition.name,
                            size=max(7, 10 * button_scale),
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            color=ft.Colors.WHITE,
                        ),
                        score_label,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=max(1, 3 * button_scale),
                    tight=True,
                ),
            )
            self.exercise_buttons[exercise] = button
            controls.append(ft.Container(left=left, top=top, content=button))

        self.hub_icon = ft.Icon(
            ft.Icons.MIC,
            size=32,
            color=ft.Colors.CYAN_300,
        )
        self.hub_label = ft.Text(
            "START",
            size=12,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
            text_align=ft.TextAlign.CENTER,
        )
        self.start_button = ft.Button(
            width=104,
            height=104,
            disabled=self.selected_exercise is None,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=52),
                padding=8,
                bgcolor="#282A36",
                color=ft.Colors.WHITE,
                side=ft.BorderSide(3, ft.Colors.AMBER_400),
            ),
            on_click=lambda _: self._start_exercise(self.selected_exercise),
            content=ft.Column(
                controls=[self.hub_icon, self.hub_label],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
                tight=True,
            ),
        )
        hub_offset = center - self.start_button.width / 2
        controls.append(
            ft.Container(left=hub_offset, top=hub_offset, content=self.start_button)
        )
        return ft.Stack(width=size, height=size, controls=controls)

    def _select_exercise(self, exercise: VocalExerciseType) -> None:
        """Select an exercise and update its guidance without starting capture."""
        if self.controller.state in (
            VocalExerciseState.PLAYING_REFERENCE,
            VocalExerciseState.RECORDING,
        ):
            return
        self.selected_exercise = exercise
        self._show_exercise_instructions(exercise)
        self.scale_settings_row.visible = exercise == VocalExerciseType.SCALE_SINGING
        self.exercise_navigation = self._build_exercise_navigation()
        workspace_row = self.exercise_workspace.content.controls[3]
        left_column = workspace_row.controls[0]
        left_column.controls[0] = self.exercise_navigation
        self._refresh_exercise_scores()
        self.start_button.disabled = False
        self.status_text.value = "Exercise selected. Start when you are ready."
        self._safe_update()

    def _build_exercise_workspace(self) -> ft.Container:
        """Build the circular exercise selector and its dynamic training panel."""
        curriculum = get_curriculum(self.selected_level)
        if self.selected_exercise not in curriculum.required_exercises:
            self.selected_exercise = None

        self.finish_button = ft.Button(
            content=ft.Text("Finish Exercise"),
            disabled=True,
            on_click=lambda _: self._finish_exercise(),
        )
        self.cancel_button = ft.OutlinedButton(
            content=ft.Text("Cancel"),
            disabled=True,
            on_click=lambda _: self._cancel_exercise(),
        )
        self.assess_button = ft.Button(
            content=ft.Text(f"Assess {curriculum.title}"),
            on_click=lambda _: self._assess_level(),
        )
        self.voice_preset_dropdown = ft.Dropdown(
            label="Voice range preset",
            width=220,
            value=self.selected_voice_preset.value,
            options=[
                ft.DropdownOption(
                    key=VocalRangePreset.MALE.value,
                    text="Male · C3–G4",
                ),
                ft.DropdownOption(
                    key=VocalRangePreset.FEMALE.value,
                    text="Female · G3–D5",
                ),
            ],
            on_select=self._on_voice_preset_changed,
        )
        self.voice_range_help = ft.Text(
            "Starting ranges only — choose the preset that feels comfortable. "
            "These are not fixed limits for your voice.",
            size=12,
            color=ft.Colors.WHITE_70,
        )
        self.scale_type_dropdown = ft.Dropdown(
            label="Scale type",
            width=180,
            value=self.selected_scale_type.value,
            options=[
                ft.DropdownOption(key=VocalScaleType.MAJOR.value, text="Major"),
                ft.DropdownOption(
                    key=VocalScaleType.NATURAL_MINOR.value,
                    text="Natural Minor",
                ),
            ],
            on_select=self._on_scale_type_changed,
        )
        self.scale_length_dropdown = ft.Dropdown(
            label="Scale length",
            width=180,
            value=self.selected_scale_length.value,
            options=[
                ft.DropdownOption(
                    key=VocalScaleLength.FIVE_NOTE.value,
                    text="Five Notes",
                ),
                ft.DropdownOption(
                    key=VocalScaleLength.FULL_OCTAVE.value,
                    text="Full Octave",
                ),
            ],
            on_select=self._on_scale_length_changed,
        )
        self.scale_direction_dropdown = ft.Dropdown(
            label="Direction",
            width=180,
            value=self.selected_scale_direction.value,
            options=[
                ft.DropdownOption(
                    key=VocalScaleDirection.ASCENDING.value,
                    text="Ascending",
                ),
                ft.DropdownOption(
                    key=VocalScaleDirection.DESCENDING.value,
                    text="Descending",
                ),
            ],
            on_select=self._on_scale_direction_changed,
        )
        self.scale_settings_row = ft.Row(
            controls=[
                self.scale_type_dropdown,
                self.scale_length_dropdown,
                self.scale_direction_dropdown,
            ],
            spacing=12,
            wrap=True,
            visible=self.selected_exercise == VocalExerciseType.SCALE_SINGING,
        )
        self.exercise_navigation = self._build_exercise_navigation()

        return ft.Container(
            padding=16,
            border=ft.Border.all(1, ft.Colors.WHITE_24),
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.BLACK),
            content=ft.Column(
                controls=[
                    ft.Text(
                        f"{curriculum.title} Vocal Practice",
                        size=21,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                    ),
                    ft.Text(
                        "Choose an exercise, review the guidance, then start when ready.",
                        color=ft.Colors.WHITE_70,
                    ),
                    ft.Row(
                        controls=[self.voice_preset_dropdown, self.voice_range_help],
                        alignment=ft.MainAxisAlignment.CENTER,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        wrap=True,
                    ),
                    ft.Row(
                        controls=[
                            ft.Column(
                                controls=[
                                    self.exercise_navigation,
                                    self.instruction_panel,
                                    self.scale_settings_row,
                                ],
                                spacing=12,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                expand=1,
                            ),
                            ft.Container(
                                content=ft.Column(
                                    controls=[
                                        self.status_text,
                                        self.target_text,
                                        ft.Column(
                                            controls=[
                                                self.target_pitch_text,
                                                self.pitch_meter,
                                                ft.Row(
                                                    controls=[
                                                        ft.Text(
                                                            "LOW",
                                                            size=10,
                                                            color=ft.Colors.WHITE_70,
                                                        ),
                                                        ft.Container(expand=True),
                                                        ft.Text(
                                                            "IN TUNE",
                                                            size=10,
                                                            color=ft.Colors.GREEN_300,
                                                        ),
                                                        ft.Container(expand=True),
                                                        ft.Text(
                                                            "HIGH",
                                                            size=10,
                                                            color=ft.Colors.WHITE_70,
                                                        ),
                                                    ],
                                                ),
                                                self.pitch_direction_text,
                                            ],
                                            spacing=5,
                                        ),
                                        ft.Row(
                                            controls=[
                                                self.live_note,
                                                ft.Column(
                                                    controls=[
                                                        ft.Text(
                                                            "LIVE PITCH",
                                                            size=11,
                                                            weight=ft.FontWeight.BOLD,
                                                            color=ft.Colors.CYAN_300,
                                                        ),
                                                        self.live_details,
                                                    ],
                                                    spacing=3,
                                                    expand=True,
                                                ),
                                                ft.Column(
                                                    controls=[
                                                        ft.Text(
                                                            "ELAPSED",
                                                            size=11,
                                                            weight=ft.FontWeight.BOLD,
                                                            color=ft.Colors.AMBER_300,
                                                        ),
                                                        self.exercise_timer,
                                                    ],
                                                    spacing=3,
                                                ),
                                            ],
                                            spacing=12,
                                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        ),
                                        ft.Row(
                                            controls=[
                                                self.finish_button,
                                                self.cancel_button,
                                            ],
                                            spacing=10,
                                            wrap=True,
                                        ),
                                        ft.Divider(color=ft.Colors.WHITE_24),
                                        self.score_text,
                                        self.assess_button,
                                        self.assessment_text,
                                    ],
                                    spacing=12,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                padding=14,
                                border=ft.Border.all(1, ft.Colors.WHITE_24),
                                border_radius=10,
                                bgcolor=ft.Colors.with_opacity(0.07, ft.Colors.WHITE),
                                expand=1,
                            ),
                        ],
                        spacing=18,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def _on_voice_preset_changed(self, event: ft.ControlEvent) -> None:
        """Update generated reference pitches to the selected starting range."""
        self.selected_voice_preset = VocalRangePreset(event.control.value)
        self.controller.reference_generator.vocal_range = vocal_range_for_preset(
            self.selected_voice_preset
        )

    def _on_scale_type_changed(self, event: ft.ControlEvent) -> None:
        """Update the selected scale quality."""
        self.selected_scale_type = VocalScaleType(event.control.value)

    def _on_scale_length_changed(self, event: ft.ControlEvent) -> None:
        """Update the selected scale length."""
        self.selected_scale_length = VocalScaleLength(event.control.value)

    def _on_scale_direction_changed(self, event: ft.ControlEvent) -> None:
        """Update the selected scale direction."""
        self.selected_scale_direction = VocalScaleDirection(event.control.value)

    def _show_exercise_instructions(self, exercise: VocalExerciseType) -> None:
        """Present concise, exercise-specific guidance in the workspace."""
        definition = EXERCISE_CATALOGUE[exercise]
        instructions = _EXERCISE_INSTRUCTIONS.get(exercise)
        if instructions is None:
            instructions = {
                "task": definition.description,
                "listen": "Listen carefully to the reference before you begin singing.",
                "focus": "Stay relaxed and aim for accurate, controlled notes.",
            }

        self.instruction_title.value = f"How to do it: {definition.name}"
        self.instruction_task.value = f"Task: {instructions['task']}"
        self.instruction_listen.value = f"Listen for: {instructions['listen']}"
        self.instruction_focus.value = f"Focus: {instructions['focus']}"

    def _start_exercise(self, exercise: VocalExerciseType) -> None:
        """Generate and play a reference; capture starts on playback completion."""
        try:
            self.selected_exercise = exercise
            is_scale = exercise == VocalExerciseType.SCALE_SINGING
            self._show_exercise_instructions(exercise)
            self.scale_settings_row.visible = is_scale
            if is_scale:
                reference = self.controller.start_exercise(
                    exercise,
                    scale_type=self.selected_scale_type,
                    scale_length=self.selected_scale_length,
                    scale_direction=self.selected_scale_direction,
                )
            else:
                reference = self.controller.start_exercise(exercise)
            target_notes = " · ".join(
                MusicTheory.midi_number_to_note_name(note)
                for note in reference.target_midi_notes
            )
            self._active_target_midi_notes = tuple(reference.target_midi_notes)
            self.target_text.value = f"Target notes: {target_notes}"
            self.target_pitch_text.value = f"Target: {target_notes}"
            self.pitch_meter.value = 0.5
            self.pitch_direction_text.value = "Sing to see live pitch accuracy"
            self.status_text.value = (
                "Playing reference… recording will start afterward."
            )
            self._set_exercise_controls(active=True, recording=False)
            self.live_note.value = "—"
            self.live_details.value = "Waiting for reference playback to finish"
            self.assessment_text.value = ""
        except Exception as error:
            self.status_text.value = f"Could not start exercise: {error}"
        self._safe_update()

    def _finish_exercise(self) -> None:
        """Stop capture and show the completed exercise score."""
        try:
            score = self.controller.finish_exercise()
            attempt = self.controller.last_attempt
            if attempt is None:
                raise RuntimeError("The completed vocal attempt is unavailable.")

            self.status_text.value = (
                "Exercise scored. Retry or continue with another exercise."
            )
            self.score_text.value = (
                f"Latest score: {score.overall_score:.1f}%  |  "
                f"Pitch: {score.pitch_accuracy_score:.1f}%  |  "
                f"Duration: {score.duration_coverage_score:.1f}%  |  "
                f"Stability: {score.stability_score:.1f}%  |  "
                f"Voiced frames: {score.voiced_frame_count}/{score.total_frame_count}"
            )
            try:
                self.persistence.record_vocal_exercise_attempt(
                    level=attempt.level,
                    score=score,
                    target_midi_notes=attempt.target_midi_notes,
                    target_duration_seconds=attempt.target_duration_seconds,
                    started_at=attempt.started_at,
                    completed_at=attempt.completed_at,
                    player_id=self.player_id,
                )
            except Exception as error:
                logger.exception("Could not save the completed Vocal Trainer attempt.")
                self.score_text.value = self.score_text.value.replace(
                    "Latest score:", "Unsaved score:"
                )
                self.status_text.value = (
                    f"Exercise scored, but the attempt could not be saved: {error}"
                )
            else:
                self.score_text.value = self.score_text.value.replace(
                    "Latest score:", "Saved score:"
                )
                try:
                    self._saved_exercise_scores = (
                        self.persistence.get_vocal_best_scores(
                            level=attempt.level,
                            player_id=self.player_id,
                        )
                    )
                except Exception:
                    logger.exception(
                        "The attempt was saved, but saved Vocal Trainer scores "
                        "could not be refreshed."
                    )
                    self._saved_exercise_scores[score.exercise_type] = max(
                        self._saved_exercise_scores.get(score.exercise_type, 0.0),
                        score.overall_score,
                    )
                    self.status_text.value = (
                        "Exercise saved, but the saved-score display could not refresh."
                    )
            self._refresh_exercise_scores()
        except Exception as error:
            self.status_text.value = f"Could not score exercise: {error}"
        self._set_exercise_controls(active=False, recording=False)
        self._apply_pending_progress_refresh()
        self._safe_update()

    def _cancel_exercise(self) -> None:
        """Cancel the current playback or recording and discard that attempt."""
        try:
            self.controller.cancel_exercise()
            self.status_text.value = "Exercise cancelled. Previous scores are retained."
        except Exception as error:
            self.status_text.value = f"Could not cancel exercise: {error}"
        self._set_exercise_controls(active=False, recording=False)
        self._apply_pending_progress_refresh()
        self._safe_update()

    def _assess_level(self) -> None:
        """Assess only persisted best scores for the selected curriculum level."""
        try:
            result = self.controller.assess_level(self._saved_exercise_scores)
            try:
                self.persistence.record_vocal_assessment(
                    result,
                    player_id=self.player_id,
                )
            except Exception as error:
                logger.exception("Could not save the Vocal Trainer assessment.")
                persistence_warning = f" Assessment could not be saved: {error}"
            else:
                persistence_warning = ""
                self.unlocked_level = result.unlocked_level
                self.controller.unlocked_level = result.unlocked_level
                self.controller.session.unlocked_level = result.unlocked_level
                self.level_selector.controls = self._build_level_cards()

            if result.passed:
                curriculum_title = get_curriculum(self.selected_level).title
                self.status_text.value = f"{curriculum_title} assessment passed."
                if self.selected_level < VocalistLevel.SENIOR:
                    next_level = VocalistLevel(int(self.selected_level) + 1)
                    next_title = get_curriculum(next_level).title
                    if persistence_warning:
                        progression_message = (
                            f"{next_title} progression was not updated because "
                            "the assessment could not be saved."
                        )
                    elif TESTING_ACCESS_ENABLED:
                        progression_message = (
                            f"{next_title} is available through testing access."
                        )
                    else:
                        progression_message = f"{next_title} progression is unlocked."
                else:
                    progression_message = "Final curriculum level completed."
                self.assessment_text.value = (
                    f"Passed — overall assessment: {result.overall_score:.1f}%. "
                    f"{progression_message}"
                )
            else:
                missing = ", ".join(
                    EXERCISE_CATALOGUE[item].name for item in result.missing_exercises
                )
                self.assessment_text.value = (
                    f"Not yet passed — overall: {result.overall_score:.1f}%. "
                    f"Required exercises still missing: {missing or 'none'}."
                )
            self.assessment_text.value += persistence_warning
        except Exception as error:
            self.assessment_text.value = f"Assessment unavailable: {error}"
        self._safe_update()

    def _handle_state_change(self, state: VocalExerciseState) -> None:
        """Reflect controller transitions on the UI event loop."""
        if state == VocalExerciseState.PLAYING_REFERENCE:
            self.hub_label.value = "LISTEN"
            self._recording_started_at = None
            self.exercise_timer.value = "00:00"
            self.hub_icon.icon = ft.Icons.VOLUME_UP
            self.status_text.value = "Playing reference…"
            self._set_exercise_controls(active=True, recording=False)
        elif state == VocalExerciseState.RECORDING:
            self.hub_label.value = "LISTENING"
            self.hub_icon.icon = ft.Icons.MIC
            self._recording_started_at = time.monotonic()
            self.exercise_timer.value = "00:00"
            self.status_text.value = "Recording — sing the reference phrase."
            self._set_exercise_controls(active=True, recording=True)
            self.live_details.value = "Listening for your voice"
        elif state == VocalExerciseState.SCORED:
            self.hub_label.value = "COMPLETE"
            self.hub_icon.icon = ft.Icons.CHECK_CIRCLE
            self._recording_started_at = None
            self._set_exercise_controls(active=False, recording=False)
        elif state in (VocalExerciseState.CANCELLED, VocalExerciseState.IDLE):
            self.hub_label.value = "START"
            self.hub_icon.icon = ft.Icons.MIC
            self._recording_started_at = None
            self.exercise_timer.value = "00:00"
            self.target_pitch_text.value = "Target: —"
            self.pitch_meter.value = 0.5
            self.pitch_direction_text.value = "Sing to see live pitch accuracy"
            self._set_exercise_controls(active=False, recording=False)
            if self.controller.last_error:
                self.status_text.value = self.controller.last_error
        if state in (
            VocalExerciseState.SCORED,
            VocalExerciseState.CANCELLED,
            VocalExerciseState.IDLE,
        ):
            self._apply_pending_progress_refresh()
        self._safe_update()

    def _handle_analysis(self, result: VocalPitchAnalysis) -> None:
        """Update live pitch feedback at a bounded UI refresh rate."""
        if self.controller.state != VocalExerciseState.RECORDING:
            return
        now = time.monotonic()
        if now - self._last_live_update < 0.10:
            return
        self._last_live_update = now
        if self._recording_started_at is not None:
            elapsed = max(0, int(now - self._recording_started_at))
            self.exercise_timer.value = f"{elapsed // 60:02d}:{elapsed % 60:02d}"
        if result.is_voiced:
            self.live_note.value = result.note_name
            self.live_details.value = (
                f"Confidence {result.confidence:.0%}  |  "
                f"Stability {result.pitch_stability_cents:.1f} cents"
            )
            if self._active_target_midi_notes and result.frequency > 0:
                detected_midi = 69 + 12 * math.log2(result.frequency / 440)
                target_midi = min(
                    self._active_target_midi_notes,
                    key=lambda note: abs(detected_midi - note),
                )
                target_name = MusicTheory.midi_number_to_note_name(target_midi)
                target_cents = (detected_midi - target_midi) * 100
                self.target_pitch_text.value = f"Target: {target_name}"
                self.pitch_meter.value = min(
                    1.0,
                    max(0.0, (target_cents + 50) / 100),
                )
                if abs(target_cents) <= 15:
                    self.pitch_direction_text.value = (
                        f"IN TUNE  ·  {target_cents:+.0f} cents"
                    )
                    self.pitch_direction_text.color = ft.Colors.GREEN_300
                elif target_cents < 0:
                    self.pitch_direction_text.value = (
                        f"LOW  ·  raise your pitch {abs(target_cents):.0f} cents"
                    )
                    self.pitch_direction_text.color = ft.Colors.AMBER_300
                else:
                    self.pitch_direction_text.value = (
                        f"HIGH  ·  lower your pitch {target_cents:.0f} cents"
                    )
                    self.pitch_direction_text.color = ft.Colors.AMBER_300
            else:
                self.pitch_direction_text.value = "Target pitch unavailable"
        else:
            self.live_note.value = "—"
            self.live_details.value = "No stable voiced pitch detected"
            self.pitch_direction_text.value = "Sing a steady note to receive feedback"
            self.pitch_meter.value = 0.5
        self._safe_update()

    def _set_exercise_controls(self, active: bool, recording: bool) -> None:
        """Enable only the controls appropriate to the current exercise state."""
        for button in self.exercise_buttons.values():
            button.disabled = active
        self.start_button.disabled = active or self.selected_exercise is None
        self.finish_button.disabled = not recording
        self.cancel_button.disabled = not active

    def _refresh_exercise_scores(self) -> None:
        """Distinguish persisted best scores from results not yet saved."""
        for exercise, label in self.exercise_score_labels.items():
            score = self.controller.exercise_scores.get((self.selected_level, exercise))
            saved_score = self._saved_exercise_scores.get(exercise)
            if score is None and saved_score is None:
                label.value = "Not completed"
            elif score is not None and (saved_score is None or score > saved_score):
                label.value = f"Unsaved best {score:.0f}%"
            else:
                label.value = f"Saved best {saved_score:.0f}%"

    def _select_level(self, level: VocalistLevel) -> None:
        """Select an available level and persist the player's selection."""
        if level > self.unlocked_level:
            return
        if self.controller.state in (
            VocalExerciseState.PLAYING_REFERENCE,
            VocalExerciseState.RECORDING,
        ):
            self.status_text.value = (
                "Finish or cancel the active exercise before changing levels."
            )
            self._safe_update()
            return
        try:
            saved_scores = self.persistence.get_vocal_best_scores(
                level=level,
                player_id=self.player_id,
            )
            self.persistence.set_vocal_training_level(
                level,
                player_id=self.player_id,
            )
        except Exception as error:
            logger.exception("Could not load or save selected Vocal Trainer level.")
            self.status_text.value = f"Could not select level: {error}"
            self._safe_update()
            return
        self.selected_level = level
        self._saved_exercise_scores = saved_scores
        self.controller.exercise_scores = {
            (level, exercise): score for exercise, score in saved_scores.items()
        }
        self.controller.level = level
        self.controller.unlocked_level = self.unlocked_level
        self.controller.session.level = level
        self.controller.session.unlocked_level = self.unlocked_level
        self.level_selector.controls = self._build_level_cards()
        self.curriculum_content = self._build_curriculum_content()
        self.content.controls[2] = self.curriculum_content
        self.exercise_workspace = self._build_exercise_workspace()
        self.content.controls[3] = self.exercise_workspace
        self._refresh_exercise_scores()
        self._safe_update()

    def on_enter(self) -> None:
        """Reload the active player's saved progression whenever the view opens."""
        if self.controller.state in (
            VocalExerciseState.PLAYING_REFERENCE,
            VocalExerciseState.RECORDING,
        ):
            return
        self._progress_refresh_pending = False
        self.player_id = self.app_state.active_player_id
        self._load_saved_progress()
        self._restore_controller_progress()
        self.level_selector.controls = self._build_level_cards()
        self.curriculum_content = self._build_curriculum_content()
        self.content.controls[2] = self.curriculum_content
        self.exercise_workspace = self._build_exercise_workspace()
        self.content.controls[3] = self.exercise_workspace
        self._refresh_exercise_scores()
        self._safe_update()

    def on_exit(self) -> None:
        """Stop an active attempt when navigating away from Vocal Trainer."""
        if self.controller.state in (
            VocalExerciseState.PLAYING_REFERENCE,
            VocalExerciseState.RECORDING,
        ):
            try:
                self.controller.cancel_exercise()
            except Exception:
                logger.exception("Could not cleanly cancel Vocal Trainer on view exit.")

    def _safe_update(self) -> None:
        """Update only while the control is attached to a live page."""
        try:
            if self.page is not None:
                self.update()
        except (RuntimeError, AssertionError):
            pass
