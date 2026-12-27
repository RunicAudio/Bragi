# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Present the Vocal Trainer curriculum and academic progression levels."""

import flet as ft

from domain.vocal_progression import PASSING_SCORE
from domain.vocal_training import (
    EXERCISE_CATALOGUE,
    VocalistLevel,
    get_curriculum,
)


class VocalTrainerView(ft.Container):
    """Show the four vocalist levels and the currently available curriculum."""

    def __init__(self) -> None:
        super().__init__()
        self.expand = True
        self.padding = 20
        self.selected_level = VocalistLevel.FRESHMAN
        self.unlocked_level = VocalistLevel.FRESHMAN

        self.level_selector = ft.Row(
            controls=self._build_level_cards(),
            spacing=12,
            wrap=True,
            alignment=ft.MainAxisAlignment.CENTER,
        )
        self.curriculum_content = ft.Column(
            controls=self._build_curriculum_content(),
            spacing=12,
        )
        self.content = ft.Column(
            controls=[
                ft.Text(
                    "Vocal Trainer",
                    size=30,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.WHITE,
                ),
                ft.Text(
                    "Develop pitch accuracy, vocal control, and musical flexibility.",
                    size=15,
                    color=ft.Colors.WHITE_70,
                ),
                self.level_selector,
                ft.Divider(color=ft.Colors.WHITE_24),
                self.curriculum_content,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _build_level_cards(self) -> list[ft.Control]:
        """Build selectable cards while keeping unearned levels locked."""
        cards = []
        for level in VocalistLevel:
            curriculum = get_curriculum(level)
            is_unlocked = level <= self.unlocked_level
            is_selected = level == self.selected_level
            status = "AVAILABLE" if is_unlocked else "LOCKED"

            cards.append(
                ft.Container(
                    width=205,
                    padding=14,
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
                                on_click=(
                                    lambda _, selected=level: self._select_level(
                                        selected
                                    )
                                ),
                            ),
                        ],
                        spacing=8,
                    ),
                )
            )
        return cards

    def _build_curriculum_content(self) -> list[ft.Control]:
        """Describe the selected level and its required exercises."""
        curriculum = get_curriculum(self.selected_level)
        exercises = [
            ft.Container(
                padding=12,
                border_radius=8,
                bgcolor=ft.Colors.with_opacity(0.10, ft.Colors.WHITE),
                content=ft.Column(
                    controls=[
                        ft.Text(
                            EXERCISE_CATALOGUE[exercise].name,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                        ft.Text(
                            EXERCISE_CATALOGUE[exercise].description,
                            color=ft.Colors.WHITE_70,
                        ),
                    ],
                    spacing=4,
                ),
            )
            for exercise in curriculum.required_exercises
        ]
        return [
            ft.Text(
                curriculum.title,
                size=24,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.CYAN_300,
            ),
            ft.Text(curriculum.objective, color=ft.Colors.WHITE),
            ft.Text(
                f"Level assessment: {PASSING_SCORE:.0f}% overall required to advance.",
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.AMBER_300,
            ),
            ft.Text(
                "Every required exercise must be completed. Your assessment is "
                "based on demonstrated performance, not accumulated XP.",
                color=ft.Colors.WHITE_70,
            ),
            ft.Text(
                "Required exercises",
                size=18,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.WHITE,
            ),
            *exercises,
            ft.Text(
                "Exercise recording, live vocal analysis, and saved progression "
                "will be connected in the upcoming implementation stages.",
                italic=True,
                color=ft.Colors.WHITE_54,
            ),
        ]

    def _select_level(self, level: VocalistLevel) -> None:
        """Select an available level and refresh its curriculum."""
        if level > self.unlocked_level:
            return
        self.selected_level = level
        self.level_selector.controls = self._build_level_cards()
        self.curriculum_content.controls = self._build_curriculum_content()
        try:
            page = self.page
        except RuntimeError:
            page = None
        if page is not None:
            self.update()
