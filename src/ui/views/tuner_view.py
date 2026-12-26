# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.

"""Show the pitch of the note being played so the instrument can be tuned."""

import time

import flet as ft

from core.app_state import ActiveViewMode, AppState
from domain.tuner_smoothing import TunerPitchSmoother


class TunerView(ft.Container):
    """Chromatic tuner dial with dynamic color changing gauge background."""

    def __init__(self) -> None:
        super().__init__()
        self.expand = True
        self.padding = 24
        self.size_change_interval = 100
        self.on_size_change = self._on_size_change
        self._layout_scale = 1.0
        self._last_layout_size = (0.0, 0.0)
        self.alignment = ft.Alignment.CENTER
        self.app_state = AppState.get_instance()
        # Smooth the tuner display without changing the raw pitch reading.
        self._pitch_smoother = TunerPitchSmoother(time_constant=0.18)
        self._display_interval = 0.10
        self._last_display_update = 0.0
        self._displayed_midi_number = None

        # Keep the tuner controls available while the view is open.
        self.txt_note = ft.Text(
            "--", size=72, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
        )
        self.txt_cents = ft.Text(
            "--", size=20, color=ft.Colors.with_opacity(0.9, ft.Colors.WHITE)
        )
        self.txt_status = ft.Text(
            "PLAY A STRING", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
        )

        self.needle_marker = ft.Container(
            width=6,
            height=36,
            bgcolor=ft.Colors.WHITE,
            border_radius=3,
        )
        self.needle_container = ft.Container(
            alignment=ft.Alignment(0, 0),
            animate=ft.Animation(
                100,
                ft.AnimationCurve.EASE_OUT,
            ),
            content=self.needle_marker,
        )
        self.track_container = ft.Container(
            content=ft.Stack(
                controls=[
                    ft.Container(
                        alignment=ft.Alignment.CENTER,
                        content=ft.VerticalDivider(
                            width=2,
                            color=ft.Colors.with_opacity(0.54, ft.Colors.WHITE),
                        ),
                    ),
                    self.needle_container,
                ]
            ),
            width=280,
            height=40,
            bgcolor=ft.Colors.with_opacity(0.38, ft.Colors.BLACK),
            border_radius=20,
        )
        self.gauge_container = ft.Container(
            content=ft.Column(
                controls=[
                    self.txt_note,
                    self.txt_cents,
                    self.track_container,
                    self.txt_status,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=16,
                tight=True,
            ),
            width=340,
            height=340,
            bgcolor=ft.Colors.with_opacity(0.6, "#2A2A3C"),
            border=ft.Border.all(4, ft.Colors.AMBER_400),
            border_radius=170,
            padding=28,
            alignment=ft.Alignment.CENTER,
        )
        self.txt_title = ft.Text(
            "CHROMATIC TUNER",
            size=18,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.CYAN_300,
        )
        self.content = self._build_layout()

        self.app_state.subscribe_pitch(self._on_pitch_changed)

    def _on_size_change(self, e: ft.LayoutSizeChangeEvent) -> None:
        """Scale the tuner gauge to the available view dimensions."""

        size = (e.width, e.height)
        if (
            min(size) <= 0
            or (
                abs(size[0] - self._last_layout_size[0]) < 2
                and abs(size[1] - self._last_layout_size[1]) < 2
            )
        ):
            return

        self._last_layout_size = size
        content_width = max(0.0, e.width - 2 * self.padding)
        content_height = max(0.0, e.height - 2 * self.padding)
        self._layout_scale = max(
            0.65,
            min(1.0, content_width / 700, content_height / 500),
        )
        self.padding = 24 if self._layout_scale >= 0.95 else 16
        self.content = self._build_layout()

        if self.page is not None:
            self.update()

    def _build_layout(self) -> ft.Control:
        """Build the tuner display using the current responsive scale."""

        scale = self._layout_scale
        gauge_size = 340 * scale
        self.txt_title.size = max(15, 18 * scale)
        self.txt_note.size = max(42, 72 * scale)
        self.txt_cents.size = max(16, 20 * scale)
        self.txt_status.size = max(13, 16 * scale)
        self.needle_marker.width = max(4, 6 * scale)
        self.needle_marker.height = max(26, 36 * scale)
        self.track_container.width = 280 * scale
        self.track_container.height = 40 * scale
        self.track_container.border_radius = 20 * scale
        self.gauge_container.width = gauge_size
        self.gauge_container.height = gauge_size
        self.gauge_container.border_radius = gauge_size / 2
        self.gauge_container.border = ft.Border.all(
            max(2, 4 * scale), ft.Colors.AMBER_400
        )
        self.gauge_container.padding = 28 * scale
        self.gauge_container.content.spacing = max(8, 16 * scale)

        return ft.Column(
            controls=[self.txt_title, self.gauge_container],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=max(12, 24 * scale),
        )

    def _on_pitch_changed(self) -> None:
        if self.page is None or self.app_state.current_view != ActiveViewMode.TUNER:
            return

        live = self.app_state.live_pitch
        now = time.monotonic()

        # Clear the display as soon as the input becomes silent.
        if live.is_silent or live.note_name == "--":
            was_active = self._displayed_midi_number is not None

            self._pitch_smoother.reset()
            self._displayed_midi_number = None

            if (
                not was_active
                and now - self._last_display_update < self._display_interval
            ):
                return

            self.gauge_container.bgcolor = ft.Colors.with_opacity(0.6, "#2A2A3C")
            self.txt_status.value = "PLAY A STRING"
            self.txt_note.value = "--"
            self.txt_cents.value = "--"
            self.needle_container.alignment = ft.Alignment(0, 0)

        else:
            note_changed = self._displayed_midi_number != live.midi_number

            # Process each pitch reading, even when the display is not refreshing.
            cents = self._pitch_smoother.update(
                midi_number=live.midi_number,
                cents=live.cents_deviation,
                timestamp=now,
            )

            # Refresh the display about 10 times per second without delaying note changes.
            if (
                not note_changed
                and now - self._last_display_update < self._display_interval
            ):
                return

            self._displayed_midi_number = live.midi_number

            self.txt_note.value = live.note_name
            self.txt_cents.value = f"{cents:+.1f} Cents"

            if abs(cents) <= 5.0:
                self.gauge_container.bgcolor = ft.Colors.with_opacity(
                    0.85, ft.Colors.GREEN_800
                )
                self.txt_status.value = "IN TUNE"
            elif abs(cents) <= 15.0:
                self.gauge_container.bgcolor = ft.Colors.with_opacity(
                    0.85, ft.Colors.AMBER_800
                )
                self.txt_status.value = "CLOSE TO PITCH"
            else:
                self.gauge_container.bgcolor = ft.Colors.with_opacity(
                    0.85, ft.Colors.RED_800
                )
                self.txt_status.value = "OUT OF TUNE"

            cents_clamped = max(-50.0, min(50.0, cents))
            needle_x = cents_clamped / 50.0
            self.needle_container.alignment = ft.Alignment(needle_x, 0)

        self._last_display_update = now

        try:
            self.update()
        except Exception:
            pass
