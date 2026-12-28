# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for responsive Trainer settings modal layout."""

from types import SimpleNamespace

import flet as ft

from core.app_state import AppState, TrainerSubMode
from ui.components.modals.filter_modal import FilterModal


def test_trainer_settings_modal_content_is_viewport_constrained_and_scrollable(
    monkeypatch,
):
    app_state = SimpleNamespace(
        trainer_mode=TrainerSubMode.SINGLE_NOTE,
        hold_duration_sec=1.0,
        set_trainer_mode=lambda mode: None,
        set_hold_duration=lambda duration: None,
    )
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )

    modal = FilterModal()

    assert modal.content.width == 400
    assert modal.content.height == 440
    assert modal.content.max_width == 400
    assert modal.content.max_height == 440
    assert modal.content.content.scroll == ft.ScrollMode.AUTO
