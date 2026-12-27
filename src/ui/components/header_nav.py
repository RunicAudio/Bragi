# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Build the top navigation bar and its player and utility controls."""

from collections.abc import Callable

import flet as ft

from core.app_state import ActiveViewMode, AppState
from ui.components.modals.help_modal import HelpModal
from ui.components.modals.player_modal import PlayerModal


class HeaderNav(ft.Container):
    """In-line header navigation with player management and utility controls."""

    def __init__(
        self,
        on_open_device: Callable[[ft.ControlEvent], None],
        on_open_instrument: Callable[[ft.ControlEvent], None],
    ) -> None:
        super().__init__()

        self.app_state = AppState.get_instance()

        self.on_open_device = on_open_device
        self.on_open_instrument = on_open_instrument

        self.width = float("inf")
        self.padding = ft.Padding.symmetric(horizontal=16, vertical=8)
        self.bgcolor = ft.Colors.with_opacity(0.85, "#1E1E2E")
        self.border_radius = 12

        # Add buttons for the main views.
        self.btn_trainer = self._make_nav_btn(
            "🎯 Trainer",
            ActiveViewMode.TRAINER,
        )
        self.btn_tuner = self._make_nav_btn(
            "🎛️ Tuner",
            ActiveViewMode.TUNER,
        )
        self.btn_ear = self._make_nav_btn(
            "🎧 Ear",
            ActiveViewMode.EAR_TRAINING,
        )
        self.btn_ear.tooltip = "Ear Training"
        self.btn_keyboard = self._make_nav_btn(
            "📚 Study",
            ActiveViewMode.STUDY,
        )
        self.btn_keyboard.tooltip = "Study"
        self.btn_vocal = self._make_nav_btn(
            "🎤 Vocal",
            ActiveViewMode.VOCAL_TRAINER,
        )
        self.btn_vocal.tooltip = "Vocal Trainer"
        self.btn_analytics = self._make_nav_btn(
            "📊 Analytics",
            ActiveViewMode.ANALYTICS,
        )

        # Add help and player controls.
        self.btn_help = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.HELP_OUTLINE, size=18),
                    ft.Text("Help"),
                ],
                spacing=6,
            ),
            on_click=self._open_help_modal,
        )

        self.btn_players = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.GROUP, size=18),
                    ft.Text("Players"),
                ],
                spacing=6,
            ),
            on_click=self._open_player_modal,
        )

        # Add clearly labeled utility controls while retaining their icons.
        btn_instrument = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.MUSIC_NOTE,
                        color=ft.Colors.AMBER_300,
                        size=18,
                    ),
                    ft.Text("Config"),
                ],
                spacing=6,
            ),
            tooltip="Instrument and string configuration",
            on_click=lambda e: self.on_open_instrument(e),
        )

        btn_audio = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.MIC,
                        color=ft.Colors.CYAN_300,
                        size=18,
                    ),
                    ft.Text("Audio Input"),
                ],
                spacing=6,
            ),
            tooltip="Select and test your audio input",
            on_click=lambda e: self.on_open_device(e),
        )

        # Arrange the header controls.
        self.content = ft.Row(
            controls=[
                # Make the Bragi logo return to the home view.
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.Image(
                                src="icons/bragi-icon-64x64.png",
                                width=28,
                                height=28,
                                error_content=ft.Icon(
                                    ft.Icons.SPEAKER_GROUP,
                                ),
                            ),
                            ft.Text(
                                "BRAGI",
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE,
                            ),
                        ],
                        spacing=8,
                    ),
                    on_click=lambda _: self.app_state.set_view(ActiveViewMode.HOME),
                    ink=True,
                    border_radius=8,
                    tooltip="Home",
                ),
                ft.VerticalDivider(
                    width=1,
                    color=ft.Colors.with_opacity(
                        0.24,
                        ft.Colors.WHITE,
                    ),
                ),
                # Add the main view buttons.
                ft.Row(
                    controls=[
                        self.btn_trainer,
                        self.btn_tuner,
                        self.btn_ear,
                        self.btn_keyboard,
                        self.btn_vocal,
                        self.btn_analytics,
                    ],
                    spacing=4,
                ),
                # Keep the main navigation and utility controls separated.
                ft.Container(expand=True),
                # Add the help and player buttons.
                self.btn_help,
                self.btn_players,
                # Add the remaining utility buttons.
                ft.Row(
                    controls=[
                        btn_instrument,
                        btn_audio,
                    ],
                    spacing=4,
                ),
            ],
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
        )

        self._update_button_styles()
        self.app_state.subscribe_view(self._on_view_changed)

    def _open_help_modal(self, e: ft.ControlEvent) -> None:
        """Open the beginner-friendly Bragi help guide."""
        target_page = e.page or self.page

        if target_page is not None:
            target_page.show_dialog(HelpModal())

    def _open_player_modal(self, e: ft.ControlEvent) -> None:
        """Open the player management dialog."""
        target_page = e.page or self.page

        if target_page is not None:
            target_page.show_dialog(PlayerModal())

    def _make_nav_btn(
        self,
        label: str,
        view_mode: ActiveViewMode,
    ) -> ft.Control:
        """Create a navigation button."""
        return ft.Button(
            content=ft.Text(label),
            on_click=lambda _: self.app_state.set_view(view_mode),
        )

    def _update_button_styles(self) -> None:
        """Update navigation button styles for the active view."""
        curr = self.app_state.current_view

        btns = [
            (self.btn_trainer, ActiveViewMode.TRAINER),
            (self.btn_tuner, ActiveViewMode.TUNER),
            (self.btn_ear, ActiveViewMode.EAR_TRAINING),
            (self.btn_keyboard, ActiveViewMode.STUDY),
            (self.btn_vocal, ActiveViewMode.VOCAL_TRAINER),
            (self.btn_analytics, ActiveViewMode.ANALYTICS),
        ]

        for btn, mode in btns:
            is_active = mode == curr

            btn.style = ft.ButtonStyle(
                color=(
                    ft.Colors.CYAN_400
                    if is_active
                    else ft.Colors.with_opacity(
                        0.7,
                        ft.Colors.WHITE,
                    )
                ),
                bgcolor=(
                    ft.Colors.with_opacity(
                        0.2,
                        ft.Colors.CYAN_700,
                    )
                    if is_active
                    else ft.Colors.TRANSPARENT
                ),
                shape=ft.RoundedRectangleBorder(radius=8),
                padding=ft.Padding.symmetric(horizontal=8, vertical=8),
            )

    def _on_view_changed(self) -> None:
        """Refresh navigation when application state changes."""
        if self.page is not None:
            try:
                self._update_button_styles()
                self.update()
            except Exception:
                pass
