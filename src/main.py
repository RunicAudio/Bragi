# ruff: noqa: E402
# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Start Bragi and connect the application views to the audio engine."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import flet as ft

from core.app_logging import configure_logging
from core.app_state import ActiveViewMode, AppState
from dsp.audio_engine import AudioEngine
from ui.app_shell import AppShell
from ui.views.analytics_view import AnalyticsView
from ui.views.ear_training_view import EarTrainingView
from ui.views.home_view import HomeView
from ui.views.keyboard_view import KeyboardView
from ui.views.trainer_view import TrainerView
from ui.views.tuner_view import TunerView
from ui.views.vocal_trainer_view import VocalTrainerView


async def main(page: ft.Page) -> None:
    configure_logging()
    page.title = "Bragi - Fretboard Mastery"
    page.window.icon = str(SRC_DIR / "assets" / "icon_windows.ico")
    # Use a comfortable default size while allowing smaller displays.
    page.window.width = 1280
    page.window.height = 800
    page.window.min_width = 960
    page.window.min_height = 640
    page.window.resizable = True
    # Keep the dark theme consistent with the rest of Bragi.
    page.dark_theme = ft.Theme(
        surfaces=ft.ThemeSurfaces.TONAL,
    )
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    # Create the shared application state and the main page layout.
    app_state = AppState.get_instance()
    # Establish injected audio dependencies before views request the singleton.
    audio_engine = AudioEngine.get_instance(
        settings_port=app_state.db,
        live_pitch_publisher=app_state.update_live_pitch,
    )
    shell = AppShell(page)
    page.add(shell)

    # Create each view once so switching pages does not rebuild it.
    home_view = HomeView()
    trainer_view = TrainerView()
    keyboard_view = KeyboardView()
    tuner_view = TunerView()
    ear_view = EarTrainingView(persistence_port=app_state.db)
    analytics_view = AnalyticsView(persistence_port=app_state.db)
    vocal_trainer_view = VocalTrainerView(persistence_port=app_state.db)

    last_routed_view = None

    def route_view() -> None:
        nonlocal last_routed_view
        view_mode = app_state.current_view

        if (
            last_routed_view == ActiveViewMode.VOCAL_TRAINER
            and view_mode != ActiveViewMode.VOCAL_TRAINER
        ):
            vocal_trainer_view.on_exit()

        if (
            last_routed_view == ActiveViewMode.EAR_TRAINING
            and view_mode != ActiveViewMode.EAR_TRAINING
        ):
            ear_view.on_exit()

        if view_mode == ActiveViewMode.HOME:
            shell.update_active_view(home_view)
        elif view_mode == ActiveViewMode.TRAINER:
            shell.update_active_view(trainer_view)
        elif view_mode == ActiveViewMode.KEYBOARD:
            shell.update_active_view(keyboard_view)
        elif view_mode == ActiveViewMode.TUNER:
            shell.update_active_view(tuner_view)
        elif view_mode == ActiveViewMode.EAR_TRAINING:
            shell.update_active_view(ear_view)
            if last_routed_view != ActiveViewMode.EAR_TRAINING:
                ear_view.on_enter()
        elif view_mode == ActiveViewMode.ANALYTICS:
            shell.update_active_view(analytics_view)
        elif view_mode == ActiveViewMode.VOCAL_TRAINER:
            shell.update_active_view(vocal_trainer_view)
            if last_routed_view != ActiveViewMode.VOCAL_TRAINER:
                vocal_trainer_view.on_enter()

        last_routed_view = view_mode

    # Change the visible page whenever the selected view changes.
    app_state.subscribe_view(route_view)
    route_view()

    # Start audio input after the page and its views are ready.
    audio_engine.set_ui_page(page)
    audio_engine.start()

    # Stop audio once when the window closes or the page disconnects.
    cleaned_up = False

    def cleanup():
        nonlocal cleaned_up

        if cleaned_up:
            return

        cleaned_up = True

        # Cancel active training attempts before stopping shared audio input.
        vocal_trainer_view.on_exit()
        ear_view.on_exit()

        # Detach the page before stopping audio so no updates reach a closed UI.
        audio_engine.set_ui_page(None)
        audio_engine.stop()

    page.on_disconnect = lambda e: cleanup()

    def on_window_event(e):
        if e.data == "close":
            cleanup()

    page.window.on_event = on_window_event

    # Center the fully initialized window before showing it to the user.
    await page.window.center()
    page.window.visible = True
    page.update()


if __name__ == "__main__":
    ft.run(
        main,
        assets_dir=str(SRC_DIR / "assets"),
        view=ft.AppView.FLET_APP_HIDDEN,
    )
