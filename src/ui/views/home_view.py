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
    """Central Bragi hub with six circular navigation buttons."""

    DESIGN_SIZE = 600
    LAYOUT_PADDING = 16

    def __init__(self) -> None:
        super().__init__()

        self.app_state = AppState.get_instance()
        self.expand = True
        self.alignment = ft.Alignment.CENTER
        self.padding = self.LAYOUT_PADDING
        self.size_change_interval = 100
        self.on_size_change = self._on_size_change
        self._last_layout_size = self.DESIGN_SIZE

        self.content = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=self._build_navigation(self.DESIGN_SIZE),
        )

    def _on_size_change(self, e: ft.LayoutSizeChangeEvent) -> None:
        """Resize the circular navigation to fit the available view area."""
        content_width = max(0.0, e.width - 2 * self.LAYOUT_PADDING)
        content_height = max(0.0, e.height - 2 * self.LAYOUT_PADDING)
        size = min(self.DESIGN_SIZE, content_width, content_height)

        if size <= 0 or abs(size - self._last_layout_size) < 1:
            return

        self._last_layout_size = size
        self.content.content = self._build_navigation(size)

        if self.page is not None:
            self.update()

    def _build_navigation(self, size: float) -> ft.Stack:
        """Build the five-view navigation ring at the requested size."""
        scale = size / self.DESIGN_SIZE

        def px(value: float) -> float:
            return value * scale

        button_size = 110
        positions = (
            ("TRAINER", ft.Icons.MUSIC_NOTE, ActiveViewMode.TRAINER, 245, 50),
            ("STUDY", ft.Icons.SCHOOL, ActiveViewMode.STUDY, 430, 185),
            ("TUNER", ft.Icons.TUNE, ActiveViewMode.TUNER, 360, 403),
            (
                "EAR TRAINING",
                ft.Icons.HEADPHONES,
                ActiveViewMode.EAR_TRAINING,
                130,
                403,
            ),
            ("ANALYTICS", ft.Icons.BAR_CHART, ActiveViewMode.ANALYTICS, 60, 185),
            ("VOCAL TRAINER", ft.Icons.MIC, ActiveViewMode.VOCAL_TRAINER, 245, 480),
        )

        controls: list[ft.Control] = [
            ft.Container(
                left=px(50),
                top=px(50),
                width=px(500),
                height=px(500),
                border=ft.Border.all(max(1, px(3)), ft.Colors.AMBER_400),
                border_radius=px(250),
                bgcolor=ft.Colors.with_opacity(0.08, "#282A36"),
            )
        ]

        for label, icon, view_mode, left, top in positions:
            controls.append(
                self._build_nav_button(
                    label,
                    icon,
                    view_mode,
                    left=px(left),
                    top=px(top),
                    scale=scale,
                    button_size=px(button_size),
                )
            )

        controls.append(
            ft.Container(
                left=px(225),
                top=px(225),
                width=px(150),
                height=px(150),
                border=ft.Border.all(max(1, px(4)), ft.Colors.AMBER_400),
                border_radius=px(75),
                bgcolor="#282A36",
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    controls=[
                        ft.Image(
                            src="icons/icon.png",
                            width=px(56),
                            height=px(56),
                            error_content=ft.Icon(
                                ft.Icons.MUSIC_NOTE,
                                size=px(42),
                                color=ft.Colors.AMBER_400,
                            ),
                        ),
                        ft.Text(
                            "BRAGI",
                            size=px(23),
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=px(5),
                    tight=True,
                ),
            )
        )

        return ft.Stack(width=size, height=size, controls=controls)

    def _build_nav_button(
        self,
        label: str,
        icon: str,
        view_mode: ActiveViewMode,
        left: float,
        top: float,
        scale: float = 1.0,
        button_size: float = 110,
    ) -> ft.Control:
        """Create a circular button positioned around the central hub."""
        return ft.Container(
            left=left,
            top=top,
            width=button_size,
            height=button_size,
            border=ft.Border.all(max(1, 2 * scale), ft.Colors.AMBER_400),
            border_radius=button_size / 2,
            bgcolor="#343449",
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=lambda e: self.app_state.set_view(view_mode),
            content=ft.Column(
                controls=[
                    ft.Icon(
                        icon,
                        size=28 * scale,
                        color=ft.Colors.CYAN_300,
                    ),
                    ft.Text(
                        label,
                        size=max(8, 11 * scale),
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6 * scale,
                tight=True,
            ),
        )
