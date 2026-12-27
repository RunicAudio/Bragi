# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Build the main Bragi window and show the selected view."""

import logging

import flet as ft

from core.app_state import ActiveViewMode, AppState
from ui.components.header_nav import HeaderNav
from ui.components.modals.device_modal import DeviceModal
from ui.components.modals.instrument_modal import InstrumentModal
from ui.components.motivational_footer import MotivationalFooter

logger = logging.getLogger("bragi.ui")


class AppShell(ft.Stack):
    """Main application shell routing views over background artwork."""

    def __init__(self, page: ft.Page) -> None:
        super().__init__()

        self.app_page = page
        self.expand = True

        self.app_state = AppState.get_instance()

        # Set the background image for each view.
        self.backgrounds = {
            ActiveViewMode.HOME: "home_bg.webp",
            ActiveViewMode.TRAINER: "trainer_bg.webp",
            ActiveViewMode.TUNER: "tuner_bg.webp",
            ActiveViewMode.EAR_TRAINING: "ear_trainer_bg.webp",
            ActiveViewMode.ANALYTICS: "analytic_bg.webp",
            ActiveViewMode.STUDY: "trainer_bg.webp",
            ActiveViewMode.VOCAL_TRAINER: "trainer_bg.webp",
        }

        # Display the selected background image.
        self.background_image = ft.Image(
            src=self.backgrounds[ActiveViewMode.HOME],
            fit="cover",
            width=float("inf"),
            height=float("inf"),
            error_content=ft.Container(
                bgcolor="#121218",
            ),
        )

        # Add the navigation bar.
        self.header_nav = HeaderNav(
            on_open_device=self._open_device_modal,
            on_open_instrument=self._open_instrument_modal,
        )
        self.header_nav.width = float("inf")

        # Show the currently selected view.
        self.view_container = ft.Container(
            expand=True,
            width=float("inf"),
            padding=16,
        )

        # Show a practice message that changes when the selected view changes.
        self.motivational_footer = MotivationalFooter()

        # Arrange the header, view, and footer.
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
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        ]

    def update_active_view(self, view_control: ft.Control) -> None:
        """Update the active view and its corresponding background."""

        current_view = self.app_state.current_view

        # Choose the background for the selected view.
        background = self.backgrounds.get(
            current_view,
            "home_bg.webp",
        )

        self.background_image.src = background

        # Replace the content with the selected view.
        self.view_container.content = view_control

        # Apply the layout changes.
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
        try:
            self._open_modal(DeviceModal(), e)
        except Exception as error:
            logger.error(
                "Could not open the audio input setup dialog: %s",
                error,
                exc_info=logger.isEnabledFor(logging.DEBUG),
            )

    def _open_instrument_modal(self, e: ft.ControlEvent) -> None:
        """Open instrument and tuning configuration."""
        self._open_modal(InstrumentModal(), e)
