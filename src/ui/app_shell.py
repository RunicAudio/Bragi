# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/ui/app_shell.py
===================
Master application container providing view-specific background artwork,
header navigation, and subview routing.
"""

import flet as ft

from core.app_state import ActiveViewMode, AppState
from ui.components.header_nav import HeaderNav
from ui.components.motivational_footer import MotivationalFooter
from ui.components.modals.device_modal import DeviceModal
from ui.components.modals.instrument_modal import InstrumentModal


class AppShell(ft.Stack):
    """Main application shell routing views over background artwork."""

    def __init__(self, page: ft.Page) -> None:
        super().__init__()

        self.app_page = page
        self.expand = True

        self.app_state = AppState.get_instance()

        # Background image assigned to each application view.
        self.backgrounds = {
            ActiveViewMode.HOME: "home_bg.png",
            ActiveViewMode.TRAINER: "trainer_bg.png",
            ActiveViewMode.TUNER: "tuner_bg.png",
            ActiveViewMode.EAR_TRAINING: "ear_trainer_bg.png",
            ActiveViewMode.ANALYTICS: "analytic_bg.png",
        }

        # Background image control.
        self.background_image = ft.Image(
            src=self.backgrounds[ActiveViewMode.HOME],
            fit="cover",
            width=float("inf"),
            height=float("inf"),
            error_content=ft.Container(
                bgcolor="#121218",
            ),
        )

        # Header navigation.
        self.header_nav = HeaderNav(
            on_open_device=self._open_device_modal,
            on_open_instrument=self._open_instrument_modal,
        )

        # Active view container.
        self.view_container = ft.Container(
            expand=True,
            padding=16,
        )

        # Shared motivational footer: its message changes only when the active view changes.
        self.motivational_footer = MotivationalFooter()

        # Main application layout.
        self.controls = [
            self.background_image,
            ft.Column(
                controls=[
                    self.header_nav,
                    self.view_container,
                    self.motivational_footer,
                ],
                expand=True,
                spacing=0,
            ),
        ]

    def update_active_view(self, view_control: ft.Control) -> None:
        """Update the active view and its corresponding background."""

        current_view = self.app_state.current_view

        # Select the appropriate background.
        background = self.backgrounds.get(
            current_view,
            "home_bg.png",
        )

        self.background_image.src = background

        # Update the displayed view.
        self.view_container.content = view_control

        # Refresh the application.
        if self.app_page is not None:
            try:
                self.app_page.update()
            except Exception:
                pass

    def _open_modal(
        self,
        modal: ft.AlertDialog,
        e: ft.ControlEvent = None,
    ) -> None:
        target_page = (e.page if e else None) or self.app_page

        if target_page is not None:
            target_page.show_dialog(modal)

    def _open_device_modal(self, e: ft.ControlEvent) -> None:
        print("[UI DEBUG] Microphone callback fired")

        try:
            modal = DeviceModal()
            print("[UI DEBUG] DeviceModal constructed successfully")

            self._open_modal(modal, e)
            print("[UI DEBUG] Modal open request sent")

        except Exception:
            import traceback
            traceback.print_exc()

    def _open_instrument_modal(self, e: ft.ControlEvent) -> None:
        """Open instrument and tuning configuration."""
        self._open_modal(InstrumentModal(), e)

