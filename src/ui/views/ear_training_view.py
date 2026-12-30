# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Show Ear Training questions, answer choices, and progress."""

import asyncio

import flet as ft

from core.app_state import ActiveViewMode, AppState
from core.persistence_ports import EarTrainingPersistencePort
from core.ear_training_session import EarTrainingSession
from domain.ear_training_engine import (
    LEVEL_EXERCISES,
    EarTrainingLevel,
    ExerciseType,
)
from ui.components.modals.active_recall_help_modal import (
    ActiveRecallHelpModal,
)


class EarTrainingView(ft.Container):
    """UI for the progressive Ear Training curriculum."""

    LEVEL_NAMES = {
        EarTrainingLevel.FOUNDATIONS: "Foundations",
        EarTrainingLevel.INTERMEDIATE: "Intermediate",
        EarTrainingLevel.ADVANCED: "Advanced",
        EarTrainingLevel.ACTIVE_RECALL: "Active Recall",
    }

    EXERCISE_NAMES = {
        ExerciseType.SINGLE_NOTE: "Single Pitch",
        ExerciseType.MELODIC_INTERVAL: "Melodic Intervals",
        ExerciseType.HARMONIC_INTERVAL: "Harmonic Intervals",
        ExerciseType.CHORD_QUALITY: "Chord Quality",
        ExerciseType.CHORD_ARPEGGIO: "Chord Arpeggios",
        ExerciseType.NOTE_IDENTIFICATION: "Note Identification",
        ExerciseType.INTERVAL_IDENTIFICATION: "Interval Identification",
        ExerciseType.CHORD_IDENTIFICATION: "Chord Identification",
        ExerciseType.CHORD_INVERSION: "Chord Inversions",
        ExerciseType.COMPOUND_INTERVAL: "Compound Intervals",
    }

    def __init__(
        self,
        persistence_port: EarTrainingPersistencePort | None = None,
    ) -> None:
        super().__init__()

        self.expand = True
        self.padding = 24
        self.size_change_interval = 100
        self.on_size_change = self._on_size_change
        self._layout_scale = 1.0
        self._last_layout_size = (0.0, 0.0)
        self._available_width = 850.0

        self.app_state = AppState.get_instance()
        self.session = EarTrainingSession(
            app_state=self.app_state,
            persistence_port=persistence_port,
        )
        self._is_active = False
        self.session.on_playback_state_change = self._dispatch_playback_state_change

        self.feedback_message = "Listen carefully, then identify what you hear."
        self.feedback_color = ft.Colors.WHITE

        self.answer_field = ft.TextField(
            label="Your Answer",
            hint_text="Type your answer",
            width=320,
            autofocus=False,
            on_submit=lambda _: self._submit_typed_answer(),
        )

        self.content = self._build_content()

    def _on_size_change(self, e: ft.LayoutSizeChangeEvent) -> None:
        """Adapt the Ear Training panel and controls to the available space."""

        size = (e.width, e.height)
        if min(size) <= 0 or (
            abs(size[0] - self._last_layout_size[0]) < 2
            and abs(size[1] - self._last_layout_size[1]) < 2
        ):
            return

        self._last_layout_size = size
        content_width = max(0.0, e.width - 2 * self.padding)
        content_height = max(0.0, e.height - 2 * self.padding)
        self._available_width = content_width
        self._layout_scale = max(
            0.7,
            min(1.0, content_width / 850, content_height / 650),
        )
        self.padding = 24 if self._layout_scale >= 0.95 else 16
        self.answer_field.width = min(320, max(220, content_width * 0.7))
        self.content = self._build_content()

        if self.page is not None:
            self.update()

    def on_enter(self) -> None:
        """Schedule the initial question playback when this view is entered."""
        self._is_active = True
        self._schedule_auto_play()

    def on_exit(self) -> None:
        """Invalidate queued playback and delayed auto-play when leaving."""
        self._is_active = False
        self.session.cancel_playback()

    def _schedule_auto_play(self) -> None:
        if self.page is None or not self._is_active:
            return

        question_generation = self.session.question_generation
        self.page.run_task(self._delayed_auto_play, question_generation)

    async def _delayed_auto_play(self, question_generation: int) -> None:
        await asyncio.sleep(1.0)

        if (
            self.page is None
            or not self._is_active
            or self.app_state.current_view != ActiveViewMode.EAR_TRAINING
            or question_generation != self.session.question_generation
            or self.session.is_answered
            or self.session.is_playback_pending
            or self.session.is_playback_ready
        ):
            return

        try:
            self.session.play_question()
            self._refresh_view()
        except (RuntimeError, ValueError) as exc:
            self.feedback_message = str(exc)
            self.feedback_color = ft.Colors.AMBER_400
            self._refresh_view()

    def _dispatch_playback_state_change(self) -> None:
        """Marshal SamplePlayer worker callbacks onto Flet's event loop."""

        page = self.page
        if page is None or not self._is_active:
            return
        try:
            page.session.connection.loop.call_soon_threadsafe(
                self._handle_playback_state_change,
                page,
            )
        except (AttributeError, RuntimeError):
            return

    def _handle_playback_state_change(self, page) -> None:
        """Refresh playback controls on the page's event loop."""

        if (
            self.page is not page
            or not self._is_active
            or self.app_state.current_view != ActiveViewMode.EAR_TRAINING
        ):
            return
        if self.session.playback_error:
            self.feedback_message = (
                f"Audio playback failed: {self.session.playback_error}. "
                "Try playing the question again."
            )
            self.feedback_color = ft.Colors.AMBER_400
        self._refresh_view()

    # Build the question and answer display.

    def _level_name(self, level: EarTrainingLevel) -> str:
        return self.LEVEL_NAMES[level]

    def _exercise_name(self, exercise: ExerciseType) -> str:
        return self.EXERCISE_NAMES.get(
            exercise,
            exercise.value.replace("_", " ").title(),
        )

    def _build_level_buttons(self) -> list[ft.Control]:
        buttons = []

        for level in LEVEL_EXERCISES:
            is_selected = level == self.session.current_level
            is_unlocked = level.value <= self.session.unlocked_level

            buttons.append(
                ft.Button(
                    content=ft.Text(self._level_name(level)),
                    disabled=False,
                    style=ft.ButtonStyle(
                        bgcolor=(ft.Colors.CYAN_700 if is_selected else None),
                        color=(ft.Colors.WHITE if is_unlocked else ft.Colors.GREY_600),
                        shape=ft.RoundedRectangleBorder(radius=10),
                    ),
                    on_click=lambda _, selected=level: self._select_level(selected),
                )
            )

        return buttons

    def _build_exercise_buttons(self) -> list[ft.Control]:
        buttons = []

        for exercise in self.session.available_exercises:
            is_selected = exercise == self.session.selected_exercise

            buttons.append(
                ft.Button(
                    content=ft.Text(self._exercise_name(exercise)),
                    style=ft.ButtonStyle(
                        bgcolor=(ft.Colors.CYAN_900 if is_selected else None),
                        shape=ft.RoundedRectangleBorder(radius=10),
                    ),
                    on_click=lambda _, selected=exercise: self._select_exercise(
                        selected
                    ),
                )
            )

        return buttons

    def _build_answer_buttons(self) -> list[ft.Control]:
        question = self.session.current_question

        if question is None:
            return []

        buttons = []

        for option in question.answer_options:
            is_correct_option = (
                self.session.is_answered and option == question.target_answer
            )

            style_color = None

            if is_correct_option:
                style_color = ft.Colors.GREEN_700

            buttons.append(
                ft.Button(
                    content=ft.Text(option),
                    width=max(110, 130 * self._layout_scale),
                    height=max(42, 48 * self._layout_scale),
                    disabled=(
                        self.session.is_answered
                        or self.session.is_playback_pending
                        or not self.session.is_playback_ready
                    ),
                    style=ft.ButtonStyle(
                        bgcolor=style_color,
                        shape=ft.RoundedRectangleBorder(radius=10),
                    ),
                    on_click=lambda _, answer=option: self._submit_answer(answer),
                )
            )

        return buttons

    def _build_typed_answer_controls(self) -> ft.Control:
        self.answer_field.disabled = (
            self.session.is_answered
            or self.session.is_playback_pending
            or not self.session.is_playback_ready
        )

        return ft.Column(
            controls=[
                self.answer_field,
                ft.Row(
                    controls=[
                        ft.Button(
                            content=ft.Text("Submit Answer"),
                            disabled=(
                                self.session.is_answered
                                or self.session.is_playback_pending
                                or not self.session.is_playback_ready
                            ),
                            on_click=lambda _: self._submit_typed_answer(),
                            style=ft.ButtonStyle(
                                bgcolor=ft.Colors.CYAN_800,
                                shape=ft.RoundedRectangleBorder(radius=10),
                            ),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.HELP_OUTLINE,
                            tooltip="Active Recall answer guide",
                            icon_color=ft.Colors.CYAN_300,
                            on_click=self._open_active_recall_help,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )

    def _open_active_recall_help(self, e: ft.Event[ft.IconButton]) -> None:
        modal = ActiveRecallHelpModal()
        target_page = e.page or self.page

        if target_page is not None:
            target_page.show_dialog(modal)

    # Handle actions in the current training session.

    def _select_level(self, level: EarTrainingLevel) -> None:
        try:
            self.session.select_level(level)
            self.answer_field.value = ""
            self.feedback_message = (
                f"{self._level_name(level)} selected. Listen to the new question."
            )
            self.feedback_color = ft.Colors.WHITE

        except (ValueError, RuntimeError) as exc:
            self.feedback_message = str(exc)
            self.feedback_color = ft.Colors.RED_400

        self._refresh_view()
        self._schedule_auto_play()

    def _select_exercise(self, exercise: ExerciseType) -> None:
        try:
            self.session.select_exercise(exercise)
            self.answer_field.value = ""
            self.feedback_message = f"{self._exercise_name(exercise)} selected."
            self.feedback_color = ft.Colors.WHITE

        except (ValueError, TypeError, RuntimeError) as exc:
            self.feedback_message = str(exc)
            self.feedback_color = ft.Colors.RED_400

        self._refresh_view()
        self._schedule_auto_play()

    def _replay_audio(self) -> None:
        try:
            self.session.replay()

            self.feedback_message = "Playing question audio..."
            self.feedback_color = ft.Colors.WHITE

        except (RuntimeError, ValueError) as exc:
            self.feedback_message = str(exc)
            self.feedback_color = ft.Colors.AMBER_400

        self._refresh_view()

    def _submit_answer(self, answer: str) -> None:
        try:
            result = self.session.submit_answer(answer)

            if result.is_correct:
                self.feedback_message = (
                    f"Correct! The answer was {result.correct_answer}."
                )
                self.feedback_color = ft.Colors.GREEN_400
            else:
                self.feedback_message = (
                    f"Incorrect. The correct answer was {result.correct_answer}."
                )
                self.feedback_color = ft.Colors.RED_400

            self.feedback_message += (
                f"\n+{result.xp_earned} XP | Response: {result.response_time_sec:.2f}s"
            )

            if result.unlocked_level > self.session.current_level.value:
                unlocked_name = self.LEVEL_NAMES[
                    EarTrainingLevel(result.unlocked_level)
                ]

                self.feedback_message += f"\nNew level unlocked: {unlocked_name}!"

        except (RuntimeError, ValueError, TypeError) as exc:
            self.feedback_message = str(exc)
            self.feedback_color = ft.Colors.AMBER_400

        self._refresh_view()

    def _submit_typed_answer(self) -> None:
        answer = (self.answer_field.value or "").strip()

        if not answer:
            self.feedback_message = "Enter an answer before submitting."
            self.feedback_color = ft.Colors.AMBER_400
            self._refresh_view()
            return

        self._submit_answer(answer)

    def _next_question(self) -> None:
        self.session.new_question()
        self.answer_field.value = ""

        self.feedback_message = "New question generated. Listen carefully."
        self.feedback_color = ft.Colors.WHITE

        self._refresh_view()
        self._schedule_auto_play()

    def _refresh_view(self) -> None:
        self.content = self._build_content()

        if self.page is not None:
            self.update()

    # Arrange the Ear Training page.

    def _build_content(self) -> ft.Control:
        question = self.session.current_question

        if question is None:
            return ft.Text(
                "Unable to generate an Ear Training question.",
                color=ft.Colors.RED_400,
            )

        scale = self._layout_scale
        panel_width = min(850, max(0, self._available_width))
        self.answer_field.width = min(320, max(220, self._available_width * 0.7))

        current_level = self.session.current_level
        level_name = self._level_name(current_level)

        exercise_name = self._exercise_name(question.exercise_type)

        answer_controls = (
            self._build_typed_answer_controls()
            if current_level == EarTrainingLevel.ACTIVE_RECALL
            else ft.Row(
                controls=self._build_answer_buttons(),
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=10,
                wrap=True,
            )
        )

        return ft.Column(
            controls=[
                # Show the page heading and controls.
                ft.Row(
                    controls=[
                        ft.Text(
                            "EAR TRAINING SUITE",
                            size=max(15, 18 * scale),
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.CYAN_300,
                        ),
                        ft.Text(
                            f"Level {current_level.value}: {level_name}",
                            size=max(12, 14 * scale),
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.AMBER_300,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    wrap=True,
                    spacing=10,
                    run_spacing=6,
                ),
                # Show the available training levels.
                ft.Column(
                    controls=[
                        ft.Text(
                            "CURRICULUM",
                            size=max(10, 12 * scale),
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREY_400,
                        ),
                        ft.Row(
                            controls=self._build_level_buttons(),
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=10,
                            wrap=True,
                        ),
                    ],
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                # Show the exercises available at the selected level.
                ft.Column(
                    controls=[
                        ft.Text(
                            "EXERCISES",
                            size=max(10, 12 * scale),
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREY_400,
                        ),
                        ft.Row(
                            controls=self._build_exercise_buttons(),
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=8,
                            wrap=True,
                        ),
                    ],
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                # Show the current question and answer choices.
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                exercise_name.upper(),
                                size=max(11, 13 * scale),
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.AMBER_300,
                            ),
                            ft.Text(
                                question.prompt,
                                size=max(18, 22 * scale),
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.VOLUME_UP,
                                icon_size=max(36, 48 * scale),
                                icon_color=ft.Colors.CYAN_400,
                                tooltip="Replay Audio",
                                disabled=(
                                    self.session.is_answered
                                    or self.session.is_playback_pending
                                ),
                                on_click=lambda _: self._replay_audio(),
                            ),
                            ft.Text(
                                f"Replays: {self.session.replay_count}",
                                size=12,
                                color=ft.Colors.GREY_400,
                            ),
                            ft.Divider(
                                color=ft.Colors.with_opacity(
                                    0.2,
                                    ft.Colors.WHITE,
                                )
                            ),
                            answer_controls,
                            ft.Text(
                                self.feedback_message,
                                size=max(12, 14 * scale),
                                color=self.feedback_color,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Button(
                                content=ft.Text("Next Question"),
                                disabled=False,
                                on_click=lambda _: self._next_question(),
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.CYAN_800,
                                    shape=ft.RoundedRectangleBorder(radius=10),
                                ),
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=18,
                        tight=True,
                    ),
                    width=panel_width,
                    bgcolor=ft.Colors.with_opacity(
                        0.8,
                        "#282A36",
                    ),
                    border_radius=16,
                    padding=32 * scale,
                ),
                # Show the player's progress.
                ft.Text(
                    (
                        f"Unlocked level: {self.session.unlocked_level}/4"
                        " | Progression requirement: "
                        "20 attempts with at least 80% accuracy"
                    ),
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=max(12, 20 * scale),
            scroll=ft.ScrollMode.AUTO,
        )
