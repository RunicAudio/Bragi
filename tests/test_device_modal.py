# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for the audio input selection modal."""

from core.app_state import AppState
from dsp.audio_engine import AudioEngine
from ui.components.modals.device_modal import DeviceModal


class FakeAudioEngine:
    SYSTEM_DEFAULT_DEVICE_KEY = AudioEngine.SYSTEM_DEFAULT_DEVICE_KEY

    def __init__(self):
        self.device_key = self.SYSTEM_DEFAULT_DEVICE_KEY
        self.asio_input_channels = []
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

    def get_asio_input_channel_options(self):
        return []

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
