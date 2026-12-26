# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Build the home page and its navigation buttons."""

import flet as ft

from core.app_state import ActiveViewMode, AppState


class HomeView(ft.Container):
    """Central Bragi hub with four responsive circular navigation buttons."""

    def __init__(self) -> None:
        super().__init__()

        self.app_state = AppState.get_instance()
        self.expand = True
        self.alignment = ft.Alignment.CENTER
        self.padding = 16

        self.content = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Container(
                expand=True,
                aspect_ratio=1,
                max_width=600,
                max_height=600,
                border=ft.Border.all(3, ft.Colors.AMBER_400),
                border_radius=999,
                bgcolor=ft.Colors.with_opacity(0.08, "#282A36"),
                padding=24,
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Container(expand=1),
                                self._build_nav_button(
                                    "TRAINER",
                                    ft.Icons.MUSIC_NOTE,
                                    ActiveViewMode.TRAINER,
                                ),
                                ft.Container(expand=1),
                            ],
                            expand=True,
                            spacing=0,
                        ),
                        ft.Row(
                            controls=[
                                self._build_nav_button(
                                    "ANALYTICS",
                                    ft.Icons.BAR_CHART,
                                    ActiveViewMode.ANALYTICS,
                                ),
                                self._build_center_hub(),
                                self._build_nav_button(
                                    "TUNER",
                                    ft.Icons.TUNE,
                                    ActiveViewMode.TUNER,
                                ),
                            ],
                            expand=True,
                            spacing=0,
                        ),
                        ft.Row(
                            controls=[
                                ft.Container(expand=1),
                                self._build_nav_button(
                                    "EAR TRAINING",
                                    ft.Icons.HEADPHONES,
                                    ActiveViewMode.EAR_TRAINING,
                                ),
                                ft.Container(expand=1),
                            ],
                            expand=True,
                            spacing=0,
                        ),
                    ],
                    expand=True,
                    spacing=0,
                ),
            ),
        )

    def _build_center_hub(self) -> ft.Control:
        """Create the central Bragi logo, sized by its grid cell."""

        return ft.Container(
            expand=True,
            aspect_ratio=1,
            border=ft.Border.all(4, ft.Colors.AMBER_400),
            border_radius=999,
            bgcolor="#282A36",
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                controls=[
                    ft.Image(
                        src="icons/icon.png",
                        width=64,
                        height=64,
                        error_content=ft.Icon(
                            ft.Icons.MUSIC_NOTE,
                            size=48,
                            color=ft.Colors.AMBER_400,
                        ),
                    ),
                    ft.Text(
                        "BRAGI",
                        size=25,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                tight=True,
            ),
        )

    def _build_nav_button(
        self,
        label: str,
        icon: str,
        view_mode: ActiveViewMode,
    ) -> ft.Control:
        """Create a circular navigation button that follows its grid cell."""

        return ft.Container(
            expand=True,
            aspect_ratio=1,
            margin=12,
            border=ft.Border.all(2, ft.Colors.AMBER_400),
            border_radius=999,
            bgcolor="#343449",
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=lambda e: self.app_state.set_view(view_mode),
            content=ft.Column(
                controls=[
                    ft.Icon(
                        icon,
                        size=32,
                        color=ft.Colors.CYAN_300,
                    ),
                    ft.Text(
                        label,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
                tight=True,
            ),
        )
