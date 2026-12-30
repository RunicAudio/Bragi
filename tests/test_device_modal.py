# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for the audio input selection modal."""

from core.app_state import AppState
from dsp.audio_engine import AudioEngine
from ui.components.modals.device_modal import DeviceModal


class FakeAudioEngine:
    SYSTEM_DEFAULT_DEVICE_KEY = AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY

    def __init__(self):
        self.device_key = self.SYSTEM_DEFAULT_DEVICE_KEY
        self.input_channels = [0]
        self.recommended = [
            {
                "id": 1,
                "key": "Windows WASAPI|Built-in Microphone|2ch",
                "name": "Built-in Microphone",
                "host_api": "Windows WASAPI",
                "channels": 2,
                "is_default": True,
            },
            {
                "id": 2,
                "key": "ASIO|Studio Interface|4ch",
                "name": "Studio Interface",
                "host_api": "ASIO",
                "channels": 4,
                "is_default": False,
            },
        ]
        self.all_devices = self.recommended + [
            {
                "id": 3,
                "key": (
                    "MME|A Very Long Input Device Name That Must Remain Readable|2ch"
                ),
                "name": "A Very Long Input Device Name That Must Remain Readable",
                "host_api": "MME",
                "channels": 2,
                "is_default": False,
            }
        ]

    def get_input_devices(self, show_all=False):
        return list(self.all_devices if show_all else self.recommended)

    def get_system_default_input_route(self):
        return {
            "id": None,
            "key": self.SYSTEM_DEFAULT_DEVICE_KEY,
            "name": "System Default",
            "host_api": "System Default",
            "is_default": True,
            "is_system_default": True,
        }

    def get_input_channel_options(self):
        return [
            ("0", "Mono — Input 1"),
            ("1", "Mono — Input 2"),
            ("0,1", "Stereo — Inputs 1 + 2"),
            ("2,3", "Stereo — Inputs 3 + 4"),
        ]

    def set_input_channels(self, selectors):
        self.input_channels = list(selectors)
        return True

    def get_selected_device_details(self):
        return {
            "route": "System Default (resolved when the stream opens)",
            "name": "Built-in Microphone",
            "host_api": "Windows WASAPI",
            "channels": 2,
            "sample_rate": 48000,
            "device_id": None,
        }


class FakeAppState:
    def subscribe_pitch(self, listener):
        self.listener = listener

    def unsubscribe_pitch(self, listener):
        if getattr(self, "listener", None) is listener:
            self.listener = None


def _make_modal(monkeypatch):
    engine = FakeAudioEngine()
    app_state = FakeAppState()
    monkeypatch.setattr(AudioEngine, "get_instance", lambda: engine)
    monkeypatch.setattr(AppState, "get_instance", lambda: app_state)
    return DeviceModal()


def test_recommended_list_includes_dynamic_system_default_and_prioritized_asio(
    monkeypatch,
):
    modal = _make_modal(monkeypatch)

    modal._populate_devices()

    radios = modal.radio_group.content.controls
    labels = [radio.label for radio in radios]

    assert labels[0] == "System Default · follows your OS input setting"
    assert "Studio Interface · ASIO" in labels[2]
    assert modal.radio_group.value == AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY


def test_all_inputs_mode_exposes_full_device_names_without_truncation(monkeypatch):
    modal = _make_modal(monkeypatch)
    modal.show_all_devices.value = True

    modal._populate_devices()

    labels = [radio.label for radio in modal.radio_group.content.controls]

    assert any(
        "A Very Long Input Device Name That Must Remain Readable · MME" in label
        for label in labels
    )


def test_technical_details_are_separate_from_device_selection(monkeypatch):
    modal = _make_modal(monkeypatch)
    modal.show_technical_details.value = True

    modal._populate_devices()

    assert modal.technical_details_container.visible is True
    assert "Audio API: Windows WASAPI" in modal.txt_technical_details.value
    assert "Native sample rate: 48000 Hz" in modal.txt_technical_details.value
    assert len(modal.radio_group.content.controls) == 3


def test_audio_input_modal_content_is_viewport_constrained_and_scrollable(
    monkeypatch,
):
    import flet as ft

    modal = _make_modal(monkeypatch)

    assert modal.content.width == 430
    assert modal.content.height == 520
    assert modal.content.max_width == 430
    assert modal.content.max_height == 520
    assert modal.content.content.scroll == ft.ScrollMode.AUTO


def test_generic_channel_selector_is_available_for_non_asio_devices(monkeypatch):
    modal = _make_modal(monkeypatch)

    modal._populate_devices()

    assert modal.input_channels_container.visible is True
    assert modal.input_channels_dropdown.label == "Input channel routing"
    assert modal.input_channels_dropdown.value == "0"
    assert [option.key for option in modal.input_channels_dropdown.options] == [
        "0",
        "1",
        "0,1",
        "2,3",
    ]


def test_generic_channel_selection_uses_engine_api(monkeypatch):
    from types import SimpleNamespace

    modal = _make_modal(monkeypatch)
    modal.input_channels_dropdown.value = "2,3"

    modal._on_input_channels_changed(
        SimpleNamespace(control=modal.input_channels_dropdown)
    )

    assert modal.audio_engine.input_channels == [2, 3]
    assert modal.input_channels_dropdown.value == "2,3"


def test_channel_selector_hides_when_device_has_no_selectable_inputs(monkeypatch):
    modal = _make_modal(monkeypatch)
    modal.audio_engine.get_input_channel_options = lambda: []

    modal._populate_devices()

    assert modal.input_channels_container.visible is False


def test_asio_devices_use_the_same_generic_channel_selector(monkeypatch):
    modal = _make_modal(monkeypatch)
    modal.audio_engine.device_key = "ASIO|Studio Interface|4ch"
    modal.audio_engine.input_channels = [0, 1]

    modal._populate_devices()

    assert modal.input_channels_container.visible is True
    assert modal.input_channels_dropdown.value == "0,1"


def test_failed_generic_channel_change_restores_current_selection(monkeypatch):
    from types import SimpleNamespace

    modal = _make_modal(monkeypatch)
    modal.audio_engine.set_input_channels = lambda _selectors: False

    modal._on_input_channels_changed(
        SimpleNamespace(control=SimpleNamespace(value="2,3"))
    )

    assert modal.input_channels_dropdown.value == "0"
