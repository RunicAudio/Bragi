# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Let the player choose a Trainer mode and set the note-hold time."""

import flet as ft

from core.app_state import AppState, TrainerSubMode


class FilterModal(ft.AlertDialog):
    """Dialog for configuring trainer mode and auto-advance hold duration."""

    def __init__(self) -> None:
        self.app_state = AppState.get_instance()
        self.radio_mode = ft.RadioGroup(
            content=ft.Column(
                controls=[
                    ft.Radio(
                        value=TrainerSubMode.SINGLE_NOTE.value,
                        label="Single Note Auto-Advance",
                    ),
                    ft.Radio(
                        value=TrainerSubMode.STRUMMED_CHORD.value,
                        label="Strummed Chord Auto-Advance",
                    ),
                    ft.Radio(
                        value=TrainerSubMode.ARPEGGIO_CHORD.value,
                        label="Arpeggio Chord Auto-Advance",
                    ),
                    ft.Radio(
                        value=TrainerSubMode.SCALE_RECOGNITION.value,
                        label="Scale Recognition Auto-Advance",
                    ),
                ],
                spacing=8,
                tight=True,
            ),
            value=self.app_state.trainer_mode.value,
            on_change=self._on_mode_selected,
        )
        self.slider_speed = ft.Slider(
            min=0.2,
            max=3.0,
            divisions=28,
            value=self.app_state.hold_duration_sec,
            label="{value}s Hold",
            on_change=self._on_slider_changed,
        )
        super().__init__(
            title=ft.Text("Training Settings", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Practice Mode",
                            size=16,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.CYAN_300,
                        ),
                        self.radio_mode,
                        ft.Divider(
                            height=16,
                            color=ft.Colors.with_opacity(0.2, ft.Colors.WHITE),
                        ),
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.TIMER, color=ft.Colors.GREEN_300),
                                ft.Text(
                                    "Auto-Advance Timing",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                            spacing=8,
                        ),
                        ft.Text(
                            "In-Tune Hold Duration (Seconds):",
                            size=14,
                            color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
                        ),
                        self.slider_speed,
                    ],
                    tight=True,
                    spacing=12,
                ),
                width=400,
                padding=12,
            ),
            actions=[
                ft.Button(content=ft.Text("Done"), on_click=lambda e: self._close(e)),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

    def _on_mode_selected(self, e: ft.ControlEvent) -> None:
        self.app_state.set_trainer_mode(TrainerSubMode(e.control.value))

    def _on_slider_changed(self, e: ft.ControlEvent) -> None:
        self.app_state.set_hold_duration(float(e.control.value))

    def _close(self, e: ft.ControlEvent) -> None:
        target_page = e.page or self.page
        if target_page is not None:
            if hasattr(target_page, "close"):
                target_page.close(self)
            else:
                self.open = False
                target_page.update()
