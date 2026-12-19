# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/ui/components/modals/active_recall_help_modal.py
====================================================
Answer-format guide for Active Recall ear training.
"""

import flet as ft


class ActiveRecallHelpModal(ft.AlertDialog):
    """Explains the required answer formats for Active Recall."""

    def __init__(self) -> None:
        super().__init__(
            title=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.HELP_OUTLINE,
                        color=ft.Colors.CYAN_300,
                    ),
                    ft.Text(
                        "Active Recall – Answer Guide",
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        self._build_exercise(
                            "1. Note Recall",
                            "Enter the note name, including its octave.",
                            "Example: C4",
                        ),
                        self._build_exercise(
                            "2. Interval Recall",
                            "Enter the starting note, followed by the interval name.",
                            "Example: C4 - Perfect Fifth",
                        ),
                        self._build_exercise(
                            "3. Chord Recall",
                            "Enter the chord root, followed by its quality.",
                            "Example: C - Major",
                        ),
                        self._build_exercise(
                            "4. Inversion Recall",
                            "Enter the chord quality, followed by its inversion.",
                            "Example: Major - First Inversion",
                        ),
                        self._build_exercise(
                            "5. Compound Interval Recall",
                            "Enter the complete compound interval name.",
                            "Example: Major Ninth",
                        ),
                        ft.Divider(color=ft.Colors.WHITE_24),
                        ft.Text(
                            "Important",
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.CYAN_300,
                        ),
                        ft.Text(
                            "• Include the octave when identifying notes.\n"
                            "• Use a hyphen between the two parts of "
                            "interval, chord, and inversion answers.\n"
                            "• Spell out interval and chord names.\n"
                            "• Enharmonic note names are accepted where "
                            "applicable.\n"
                            "• Answers are checked against the current "
                            "question.",
                            size=12,
                        ),
                    ],
                    tight=True,
                    spacing=12,
                    scroll=ft.ScrollMode.AUTO,
                ),
                width=500,
                height=480,
                padding=12,
            ),
            actions=[
                ft.Button(
                    content=ft.Text("Close"),
                    on_click=self._close,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

    @staticmethod
    def _build_exercise(
        title: str,
        instruction: str,
        example: str,
    ) -> ft.Control:
        return ft.Column(
            controls=[
                ft.Text(
                    title,
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.CYAN_300,
                ),
                ft.Text(instruction, size=12),
                ft.Text(
                    example,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.AMBER_300,
                ),
            ],
            spacing=3,
            tight=True,
        )

    def _close(self, e: ft.ControlEvent) -> None:
        target_page = e.page or self.page

        if target_page is not None:
            target_page.pop_dialog()
