# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Let the player choose and test an audio input device."""

import logging

import flet as ft

from core.app_logging import set_developer_diagnostics
from core.app_state import AppState
from dsp.audio_engine import AudioEngine
from ui.components.modals.modal_layout import scrollable_modal_content


class DeviceModal(ft.AlertDialog):
    """Modal popup dialog for selecting audio input device and testing mic input."""

    def __init__(self) -> None:
        self.audio_engine = AudioEngine.get_instance()
        self.app_state = AppState.get_instance()

        self.pb_level = ft.ProgressBar(
            value=0.0, width=320, max_width=320, color=ft.Colors.GREEN_400
        )
        self.txt_live_status = ft.Text(
            "Live Input: --", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
        )

        self.show_all_devices = ft.Checkbox(
            label="Show all available inputs",
            value=False,
            on_change=self._on_device_visibility_changed,
        )
        self.show_technical_details = ft.Checkbox(
            label="Show technical details",
            value=False,
            on_change=self._on_technical_details_changed,
        )
        self.txt_technical_details = ft.Text(size=11, selectable=True)
        self.technical_details_container = ft.Container(
            content=self.txt_technical_details,
            visible=False,
            padding=8,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.WHITE)),
            border_radius=6,
        )
        self.developer_diagnostics = ft.Checkbox(
            label="Developer diagnostics (verbose terminal output)",
            value=logging.getLogger("bragi").isEnabledFor(logging.DEBUG),
            on_change=self._on_diagnostics_changed,
        )
        self.input_channels_dropdown = ft.Dropdown(
            label="Input channel routing",
            hint_text="Choose one mono input or a stereo pair",
            width=390,
            max_width=390,
            options=[],
            on_select=self._on_input_channels_changed,
        )
        self.input_channels_notice = ft.Text(
            "Mono uses one physical input. Stereo averages the two selected inputs "
            "to mono for pitch detection.",
            size=11,
            color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
        )
        self.input_channels_container = ft.Container(
            content=ft.Column(
                controls=[self.input_channels_dropdown, self.input_channels_notice],
                spacing=4,
            ),
            visible=False,
        )
        self.txt_device_notice = ft.Text(
            "Recommended routes are shown first. Show all available inputs "
            "to view every detected driver/API route.",
            size=11,
            color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
        )

        self.radio_group = ft.RadioGroup(
            content=ft.Column(controls=[], spacing=8, scroll=ft.ScrollMode.AUTO),
            on_change=self._on_radio_changed,
        )

        self._populate_devices()

        super().__init__(
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.MIC, color=ft.Colors.AMBER_300),
                    ft.Text("Audio Input", weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=scrollable_modal_content(
                controls=[
                    ft.Text(
                        "INPUT DEVICE",
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE),
                    ),
                    self.show_all_devices,
                    self.show_technical_details,
                    self.developer_diagnostics,
                    self.txt_device_notice,
                    self.input_channels_container,
                    self.technical_details_container,
                    ft.Container(
                        content=self.radio_group,
                        height=220,
                        width=390,
                        max_width=390,
                        border=ft.Border.all(
                            1, ft.Colors.with_opacity(0.2, ft.Colors.WHITE)
                        ),
                        border_radius=8,
                        padding=8,
                    ),
                    ft.Divider(
                        height=12,
                        color=ft.Colors.with_opacity(0.2, ft.Colors.WHITE),
                    ),
                    ft.Text(
                        "LIVE INPUT TEST",
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.CYAN_300,
                    ),
                    self.pb_level,
                    self.txt_live_status,
                ],
                width=430,
                height=520,
                padding=12,
                spacing=10,
            ),
            actions=[
                ft.Button(
                    content=ft.Text("Refresh List"),
                    on_click=lambda e: self._refresh_devices(e),
                ),
                ft.Button(content=ft.Text("Done"), on_click=lambda e: self._close(e)),
            ],
            actions_alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            on_dismiss=self._on_dismiss,
        )

        self.app_state.subscribe_pitch(self._on_pitch_update)

    def _populate_devices(self) -> None:
        """Render a compact, readable list without changing the active input."""
        self.radio_group.on_change = None
        self.txt_device_notice.value = (
            "Recommended routes are shown first. Show all available inputs "
            "to view every detected driver/API route."
        )
        self.txt_device_notice.color = ft.Colors.with_opacity(0.7, ft.Colors.WHITE)
        self.txt_device_notice.visible = True

        devices = self.audio_engine.get_input_devices(
            show_all=bool(self.show_all_devices.value)
        )
        system_default_route = self.audio_engine.get_system_default_input_route()
        if system_default_route is not None:
            devices.insert(0, system_default_route)
        current_key = self.audio_engine.device_key
        radios = []

        for dev in devices:
            device_key = dev["key"]
            if dev.get("is_system_default"):
                label = "System Default · follows your OS input setting"
            else:
                name = " ".join(str(dev["name"]).split())
                api = str(dev["host_api"])
                if api.casefold() == "windows wasapi":
                    api = "WASAPI"
                elif api.casefold() == "windows directsound":
                    api = "DirectSound"
                elif api.casefold() == "windows wdm-ks":
                    api = "WDM-KS"

                label = f"{name} · {api}"
                if dev["is_default"]:
                    label += " · Current default endpoint"

            radios.append(
                ft.Radio(
                    value=device_key,
                    label=label,
                )
            )

        self.radio_group.content.controls = radios

        available_keys = {dev["key"] for dev in devices}
        active_device = next(
            (dev for dev in devices if dev["key"] == current_key),
            None,
        )
        if active_device is None and current_key:
            key_parts = current_key.split("|", 2)
            if len(key_parts) == 3:
                active_device = {
                    "host_api": key_parts[0],
                    "name": key_parts[1],
                }
        channel_options = self.audio_engine.get_input_channel_options()
        self.input_channels_container.visible = bool(channel_options)
        self.input_channels_dropdown.options = [
            ft.DropdownOption(key=value, text=label) for value, label in channel_options
        ]
        current_selectors = self.audio_engine.input_channels
        current_value = ",".join(str(channel) for channel in current_selectors)
        available_values = {value for value, _label in channel_options}
        self.input_channels_dropdown.value = (
            current_value if current_value in available_values else None
        )
        if current_key in available_keys:
            self.radio_group.value = current_key
        elif current_key:
            active_name = active_device["name"] if active_device else "the active input"
            self.txt_device_notice.value = (
                f"Currently active: {active_name}. "
                "Turn on Show all available inputs to select it."
            )
            self.txt_device_notice.color = ft.Colors.AMBER_300
            self.txt_device_notice.visible = True
            self.radio_group.value = None
        elif devices:
            default_device = next(
                (dev for dev in devices if dev["is_default"]),
                devices[0],
            )
            self.radio_group.value = default_device["key"]
        else:
            self.txt_device_notice.value = "No compatible input devices found."
            self.txt_device_notice.color = ft.Colors.RED_300
            self.txt_device_notice.visible = True
            self.radio_group.value = None

        self.radio_group.on_change = self._on_radio_changed
        self._refresh_technical_details()

    def _on_device_visibility_changed(self, e: ft.ControlEvent) -> None:
        """Refresh the list when all-endpoint visibility changes."""
        self._populate_devices()
        if self.page:
            self.update()

    def _on_technical_details_changed(self, e: ft.ControlEvent) -> None:
        """Show or hide technical details for the currently selected route."""
        self._refresh_technical_details()
        if self.page:
            self.update()

    def _refresh_technical_details(self) -> None:
        """Render diagnostic metadata without adding more selectable endpoints."""
        visible = bool(self.show_technical_details.value)
        self.technical_details_container.visible = visible
        if not visible:
            return

        try:
            details = self.audio_engine.get_selected_device_details()
            self.txt_technical_details.value = (
                f"Route: {details['route']}\n"
                f"Input: {details['name']}\n"
                f"Audio API: {details['host_api']}\n"
                f"Available channels: {details['channels']}\n"
                f"Native sample rate: {details['sample_rate']} Hz\n"
                f"PortAudio device index: {details['device_id']}"
            )
        except Exception as error:
            self.txt_technical_details.value = f"Technical details unavailable: {error}"

    def _on_diagnostics_changed(self, e: ft.ControlEvent) -> None:
        """Enable or disable detailed audio diagnostics in the terminal."""
        set_developer_diagnostics(bool(e.control.value))

    def _on_radio_changed(self, e: ft.ControlEvent) -> None:
        device_key = e.control.value

        if not device_key or device_key == self.audio_engine.device_key:
            return

        self.audio_engine.set_device(device_key)

        # The audio engine may reject a device if it cannot open its input stream.
        # Refresh the selection so it shows the input that is actually active.
        self._populate_devices()
        if self.page:
            self.update()

    def _on_input_channels_changed(self, e: ft.ControlEvent) -> None:
        value = e.control.value
        if not value:
            return
        selectors = [int(channel) for channel in value.split(",")]
        if not self.audio_engine.set_input_channels(selectors):
            self.input_channels_dropdown.value = ",".join(
                str(channel) for channel in self.audio_engine.input_channels
            )
        self._refresh_technical_details()
        try:
            page = self.page
        except RuntimeError:
            page = None
        if page:
            self.update()

    def _refresh_devices(self, e: ft.ControlEvent) -> None:
        self.audio_engine.stop()

        # Restore the saved input if it is still connected; otherwise use
        # the current system default. Then reload routing for the active device.
        self.audio_engine._initialize_input_device()
        self.audio_engine._load_input_channels()

        self._populate_devices()
        self.audio_engine.start()

        if self.page:
            self.update()

    def _on_dismiss(self, e: ft.ControlEvent) -> None:
        """Release the live-pitch subscription when the dialog is dismissed."""
        self.app_state.unsubscribe_pitch(self._on_pitch_update)

    def _on_pitch_update(self) -> None:
        live = self.app_state.live_pitch
        level = min(1.0, live.rms_level * 30.0)
        self.pb_level.value = level

        if live.is_silent or live.note_name == "--":
            self.txt_live_status.value = (
                f"Signal Level: {int(level * 100)}% (Listening...)"
            )
            self.txt_live_status.color = ft.Colors.WHITE
        else:
            self.txt_live_status.value = (
                f"Detected: {live.note_name} ({live.cents_deviation:+.1f}c)"
            )
            self.txt_live_status.color = ft.Colors.GREEN_400

        if self.page:
            try:
                self.update()
            except Exception:
                pass

    def _close(self, e: ft.ControlEvent) -> None:
        target_page = e.page or self.page
        if target_page is not None:
            if hasattr(target_page, "close"):
                target_page.close(self)
            else:
                self.open = False
                target_page.update()
