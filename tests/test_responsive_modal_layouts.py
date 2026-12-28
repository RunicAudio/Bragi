# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Responsive sizing and scrolling tests for secondary modal layouts."""

from types import SimpleNamespace

import flet as ft

from core.app_state import AppState
from domain.instrument_definitions import InstrumentType, get_standard_configuration
from ui.components.modals.active_recall_help_modal import ActiveRecallHelpModal
from ui.components.modals.instrument_modal import InstrumentModal
from ui.components.modals.player_modal import PlayerModal


class FakeDatabase:
    def get_players(self):
        return []


class FakeAppState:
    def __init__(self):
        self.db = FakeDatabase()
        self.active_player_id = 1
        self.instrument_configuration = get_standard_configuration(
            InstrumentType.GUITAR
        )
        self.study_instrument_mode = "Fretboard"
        self.keyboard_key_count = 61


class FakePage:
    def __init__(self):
        self.dialog = None

    def show_dialog(self, dialog):
        self.dialog = dialog


def _assert_scrollable_content(dialog, width, height):
    assert dialog.content.width == width
    assert dialog.content.height == height
    assert dialog.content.max_width == width
    assert dialog.content.max_height == height
    assert dialog.content.content.scroll == ft.ScrollMode.AUTO


def test_instrument_configuration_modal_is_viewport_constrained(monkeypatch):
    app_state = FakeAppState()
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )

    modal = InstrumentModal()

    _assert_scrollable_content(modal, 440, 560)


def test_player_management_modal_is_viewport_constrained(monkeypatch):
    app_state = FakeAppState()
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )

    modal = PlayerModal()

    _assert_scrollable_content(modal, 520, 560)


def test_active_recall_help_modal_is_viewport_constrained():
    modal = ActiveRecallHelpModal()

    _assert_scrollable_content(modal, 500, 480)


def test_player_rename_dialog_is_viewport_constrained(monkeypatch):
    app_state = FakeAppState()
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )
    modal = PlayerModal()
    page = FakePage()

    modal._show_rename_dialog(1, "Test Player", SimpleNamespace(page=page))

    _assert_scrollable_content(page.dialog, 360, 180)


def test_player_delete_confirmation_is_viewport_constrained(monkeypatch):
    app_state = FakeAppState()
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )
    modal = PlayerModal()
    page = FakePage()

    modal._show_delete_confirmation(1, "Test Player", SimpleNamespace(page=page))

    _assert_scrollable_content(page.dialog, 460, 360)


def test_player_reset_confirmation_is_viewport_constrained(monkeypatch):
    app_state = FakeAppState()
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )
    modal = PlayerModal()
    page = FakePage()

    modal._show_reset_confirmation(1, "Test Player", SimpleNamespace(page=page))

    _assert_scrollable_content(page.dialog, 460, 320)
