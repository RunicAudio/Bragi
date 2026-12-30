# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Show the active player's practice history and progress."""

import flet as ft

from core.app_state import ActiveViewMode, AppState
from core.persistence_ports import AnalyticsQueryPort
from domain.gamification_policy import SYSTEM_BADGES, MasteryTier


class AnalyticsView(ft.Container):
    """Player-scoped analytics dashboard backed by persisted attempt history."""

    VIEW_NAMES = {
        "TRAINER": "Trainer",
        "TUNER": "Tuner",
        "EAR_TRAINING": "Ear Training",
        "STUDY": "Study",
        "ANALYTICS": "Analytics",
        "HOME": "Home",
    }

    TRAINER_MODE_NAMES = {
        "SINGLE_NOTE": "Single Note Recognition",
        "STRUMMED_CHORD": "Strummed Chords",
        "ARPEGGIO_CHORD": "Arpeggiated Chords",
        "SCALE_RECOGNITION": "Scale Recognition",
    }

    EXERCISE_NAMES = {
        "single_note": "Single Pitch",
        "melodic_interval": "Melodic Intervals",
        "harmonic_interval": "Harmonic Intervals",
        "chord_quality": "Chord Quality",
        "chord_arpeggio": "Chord Arpeggios",
        "note_identification": "Note Identification",
        "interval_identification": "Interval Identification",
        "chord_identification": "Chord Identification",
        "chord_inversion": "Chord Inversions",
        "compound_interval": "Compound Intervals",
    }

    def __init__(
        self,
        persistence_port: AnalyticsQueryPort | None = None,
    ) -> None:
        super().__init__()
        self.expand = True
        self.bgcolor = "#101827"
        self.padding = 24
        self.size_change_interval = 100
        self.on_size_change = self._on_size_change
        self._last_layout_size = (0.0, 0.0)
        self.app_state = AppState.get_instance()
        self.persistence = persistence_port or self.app_state.db
        self.app_state.subscribe_gamification(self._on_gamification_changed)
        self.app_state.subscribe_view(self._on_view_changed)
        self.content = self._build_content()

    def _on_size_change(self, e: ft.LayoutSizeChangeEvent) -> None:
        """Adjust dashboard gutters without re-querying persisted analytics."""

        size = (e.width, e.height)
        if min(size) <= 0 or (
            abs(size[0] - self._last_layout_size[0]) < 2
            and abs(size[1] - self._last_layout_size[1]) < 2
        ):
            return

        self._last_layout_size = size
        self.padding = 24 if e.width >= 1100 else 16

        if self.page is not None:
            self.update()

    @staticmethod
    def _metric_card(label: str, value: str, color) -> ft.Control:
        return ft.Container(
            col={"xs": 12, "sm": 6, "lg": 3},
            content=ft.Column(
                controls=[
                    ft.Text(label, size=12, color=ft.Colors.GREY_400),
                    ft.Text(value, size=22, weight=ft.FontWeight.BOLD, color=color),
                ],
                spacing=5,
                tight=True,
            ),
            bgcolor="#29384A",
            border_radius=10,
            padding=14,
        )

    @staticmethod
    def _section(
        title: str,
        controls: list[ft.Control],
        col: int | dict = 12,
        centered: bool = False,
    ) -> ft.Control:
        return ft.Container(
            col=col,
            content=ft.Column(
                controls=[
                    ft.Text(
                        title.upper(),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.CYAN_300,
                    ),
                    *controls,
                ],
                spacing=10,
                tight=True,
                horizontal_alignment=(
                    ft.CrossAxisAlignment.CENTER
                    if centered
                    else ft.CrossAxisAlignment.START
                ),
            ),
            bgcolor="#202B3A",
            border_radius=12,
            padding=16,
        )

    @staticmethod
    def _breakdown_rows(
        breakdown: dict,
        names: dict | None = None,
        show_speed: bool = True,
        centered: bool = False,
    ) -> list[ft.Control]:
        if not breakdown:
            return [
                ft.Text(
                    "No recorded attempts yet.",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER if centered else ft.TextAlign.START,
                )
            ]

        rows = []
        for key, values in breakdown.items():
            label = (names or {}).get(key, key.replace("_", " ").title())
            speed = values.get("avg_response_speed_sec", 0.0)
            attempts = values.get("attempts", 0)
            correct = values.get("correct", 0)
            accuracy = values.get(
                "accuracy_percentage",
                correct / attempts * 100.0 if attempts else 0.0,
            )
            details = (
                f"{attempts} attempts  ·  "
                f"{correct} correct  ·  "
                f"{accuracy:.1f}% accuracy"
            )
            if show_speed:
                details += f"  ·  {speed:.2f}s avg"
            rows.append(
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text(
                                    label,
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.WHITE,
                                    text_align=ft.TextAlign.CENTER
                                    if centered
                                    else ft.TextAlign.START,
                                ),
                                ft.Text(
                                    details,
                                    size=11,
                                    color=ft.Colors.GREY_400,
                                    text_align=ft.TextAlign.CENTER
                                    if centered
                                    else ft.TextAlign.START,
                                ),
                            ],
                            spacing=2,
                            expand=not centered,
                            horizontal_alignment=(
                                ft.CrossAxisAlignment.CENTER
                                if centered
                                else ft.CrossAxisAlignment.START
                            ),
                        ),
                    ],
                    alignment=(
                        ft.MainAxisAlignment.CENTER
                        if centered
                        else ft.MainAxisAlignment.START
                    ),
                )
            )
        return rows

    def _build_badges(self) -> ft.Control:
        unlocked_ids = self.app_state.unlocked_badge_ids
        available_badges = [badge for badge in SYSTEM_BADGES if badge.available]
        planned_count = len(SYSTEM_BADGES) - len(available_badges)
        unlocked_available = sum(
            1 for badge in available_badges if badge.id in unlocked_ids
        )
        badge_controls = []

        for badge in SYSTEM_BADGES:
            is_unlocked = badge.available and badge.id in unlocked_ids
            icon_color = (
                ft.Colors.AMBER_400
                if badge.tier == MasteryTier.HERO and is_unlocked
                else ft.Colors.CYAN_400
                if is_unlocked
                else ft.Colors.GREY_600
            )
            badge_controls.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Icon(
                                ft.Icons.EMOJI_EVENTS if is_unlocked else ft.Icons.LOCK,
                                color=icon_color,
                                size=26,
                            ),
                            ft.Text(
                                badge.title,
                                size=11,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE
                                if is_unlocked
                                else ft.Colors.GREY_400,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                badge.tier.value if badge.available else "Planned",
                                size=10,
                                color=ft.Colors.GREY_500,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                    ),
                    bgcolor="#34465C" if is_unlocked else "#202B3A",
                    border_radius=10,
                    padding=8,
                    width=132,
                )
            )

        return self._section(
            f"Badges ({unlocked_available}/{len(available_badges)} available unlocked"
            + (f" · {planned_count} planned" if planned_count else "")
            + ")",
            [
                ft.Row(
                    controls=badge_controls,
                    wrap=True,
                    spacing=10,
                    run_spacing=10,
                )
            ],
        )

    def _build_content(self) -> ft.Control:
        profile = self.app_state.user_profile
        boss = self.app_state.hero_boss
        player_id = self.app_state.active_player_id
        summary = self.persistence.get_analytics_summary(player_id=player_id)
        ear = self.persistence.get_ear_training_analytics(player_id=player_id)

        trainer_breakdown = summary.get("trainer_mode_breakdown", {})
        view_breakdown = summary.get("view_breakdown", {})
        target_breakdown = summary.get("target_breakdown", {})
        target_breakdown = dict(
            sorted(
                target_breakdown.items(),
                key=lambda item: item[1].get("attempts", 0),
                reverse=True,
            )[:12]
        )
        ear_exercises = ear.get("exercise_breakdown", {})
        ear_levels = ear.get("level_breakdown", {})
        ear_answers = {}
        for exercise, answer_values in ear.get("answer_breakdown", {}).items():
            exercise_label = self.EXERCISE_NAMES.get(
                exercise, exercise.replace("_", " ").title()
            )
            for answer, values in answer_values.items():
                ear_answers[f"{exercise_label} · {answer}"] = values
        ear_weak_areas = dict(
            sorted(
                ear_answers.items(),
                key=lambda item: (
                    item[1].get("accuracy_percentage", 0.0),
                    -item[1].get("attempts", 0),
                ),
            )[:10]
        )

        activity = summary.get("daily_activity", [])
        activity_controls = [
            ft.Text(
                f"{item['date']}: {item['attempts']} attempts, "
                f"{item['correct']} correct",
                size=11,
                color=ft.Colors.GREY_300,
            )
            for item in activity
        ] or [
            ft.Text(
                "No recent practice activity recorded.",
                size=12,
                color=ft.Colors.GREY_400,
            )
        ]

        boss_section = self._section(
            "Hero Level Challenge",
            [
                ft.Text(
                    "Complete 50 consecutive notes, chords, and arpeggios "
                    "under 2 seconds each.",
                    size=12,
                    color=ft.Colors.GREY_300,
                ),
                ft.Row(
                    controls=[
                        ft.Text(
                            f"Notes: {boss.consecutive_notes_under_2s}/50",
                            color=ft.Colors.WHITE,
                        ),
                        ft.Text(
                            f"Chords: {boss.consecutive_chords_under_2s}/50",
                            color=ft.Colors.WHITE,
                        ),
                        ft.Text(
                            f"Arpeggios: {boss.consecutive_arpeggios_under_2s}/50",
                            color=ft.Colors.WHITE,
                        ),
                    ],
                    wrap=True,
                    spacing=18,
                ),
            ],
            col={"xs": 12, "lg": 6},
        )

        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(
                            "ANALYTICS & PROGRESSION",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.CYAN_300,
                        ),
                        ft.Text(
                            f"Total XP: {profile.total_xp}  ·  Level {profile.user_level}",
                            size=14,
                            color=ft.Colors.GREEN_400,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    wrap=True,
                ),
                ft.ResponsiveRow(
                    controls=[
                        self._metric_card(
                            "Practice Attempts",
                            str(summary.get("total_attempts", 0)),
                            ft.Colors.WHITE,
                        ),
                        self._metric_card(
                            "Overall Accuracy",
                            f"{summary.get('accuracy_percentage', 0.0):.1f}%",
                            ft.Colors.GREEN_300,
                        ),
                        self._metric_card(
                            "Average Response",
                            f"{summary.get('avg_response_speed_sec', 0.0):.2f}s",
                            ft.Colors.CYAN_300,
                        ),
                        self._metric_card(
                            "Correct-Answer Streak",
                            str(profile.current_streak),
                            ft.Colors.AMBER_300,
                        ),
                    ],
                    spacing=10,
                    run_spacing=10,
                ),
                ft.ResponsiveRow(
                    controls=[
                        self._section(
                            "Performance by View",
                            self._breakdown_rows(view_breakdown, self.VIEW_NAMES),
                            col={"xs": 12, "lg": 6},
                        ),
                        self._section(
                            "Trainer Performance",
                            self._breakdown_rows(
                                trainer_breakdown, self.TRAINER_MODE_NAMES
                            ),
                            col={"xs": 12, "lg": 6},
                        ),
                    ],
                    spacing=14,
                    run_spacing=14,
                ),
                ft.ResponsiveRow(
                    controls=[
                        self._section(
                            "Most Practiced Targets",
                            self._breakdown_rows(target_breakdown, show_speed=False),
                            col={"xs": 12, "lg": 6},
                        ),
                        self._section(
                            "Ear Training Weak Areas",
                            self._breakdown_rows(
                                ear_weak_areas,
                                show_speed=False,
                            ),
                            col={"xs": 12, "lg": 6},
                        ),
                    ],
                    spacing=14,
                    run_spacing=14,
                ),
                ft.ResponsiveRow(
                    controls=[
                        self._section(
                            "Recent Practice Activity",
                            activity_controls,
                            col={"xs": 12, "lg": 6},
                        ),
                        boss_section,
                    ],
                    spacing=14,
                    run_spacing=14,
                ),
                self._section(
                    "Ear Training Overview",
                    [
                        ft.Row(
                            controls=[
                                ft.Text(
                                    f"Attempts: {ear.get('total_attempts', 0)}",
                                    color=ft.Colors.WHITE,
                                ),
                                ft.Text(
                                    f"Accuracy: {ear.get('accuracy_percentage', 0.0):.1f}%",
                                    color=ft.Colors.WHITE,
                                ),
                                ft.Text(
                                    f"Avg response: {ear.get('avg_response_speed_sec', 0.0):.2f}s",
                                    color=ft.Colors.WHITE,
                                ),
                                ft.Text(
                                    f"Avg replays: {ear.get('avg_replay_count', 0.0):.2f}",
                                    color=ft.Colors.WHITE,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            wrap=True,
                            spacing=18,
                        ),
                        ft.Text(
                            "By exercise",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.AMBER_300,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        *self._breakdown_rows(
                            ear_exercises,
                            self.EXERCISE_NAMES,
                            show_speed=False,
                            centered=True,
                        ),
                        ft.Text(
                            "By curriculum level",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.AMBER_300,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        *self._breakdown_rows(
                            ear_levels,
                            {
                                "1": "Foundations",
                                "2": "Intermediate",
                                "3": "Advanced",
                                "4": "Active Recall",
                            },
                            show_speed=False,
                            centered=True,
                        ),
                    ],
                    col=12,
                    centered=True,
                ),
                self._build_badges(),
            ],
            spacing=14,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _on_view_changed(self) -> None:
        if self.app_state.current_view != ActiveViewMode.ANALYTICS:
            return

        was_unlocked = "an_b1" in self.app_state.unlocked_badge_ids
        self.app_state.unlock_badge("an_b1")
        self.content = self._build_content()
        if was_unlocked and self.page is not None:
            self.update()

    def _on_gamification_changed(self) -> None:
        if self.page is not None:
            self.content = self._build_content()
            self.update()
