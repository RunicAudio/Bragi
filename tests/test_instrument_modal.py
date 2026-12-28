# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for instrument configuration modal persistence."""

from types import SimpleNamespace

from core.app_state import AppState
from domain.instrument_definitions import InstrumentType, get_standard_configuration
from ui.components.modals.instrument_modal import InstrumentModal


def test_saving_standard_banjo_configuration_preserves_fifth_string_start_fret(
    monkeypatch,
):
    original = get_standard_configuration(InstrumentType.BANJO)
    saved_configurations = []
    app_state = SimpleNamespace(
        instrument_configuration=original,
        study_instrument_mode="Fretboard",
        keyboard_key_count=61,
        set_instrument_configuration=saved_configurations.append,
        set_study_instrument_mode=lambda mode: None,
    )
    monkeypatch.setattr(
        AppState,
        "get_instance",
        classmethod(lambda cls: app_state),
    )

    modal = InstrumentModal()
    modal._close = lambda e=None: None

    modal._save(None)

    assert len(saved_configurations) == 1
    saved = saved_configurations[0]
    fifth_string = saved.get_string(5)

    assert saved.instrument_type == InstrumentType.BANJO
    assert fifth_string.note == "G"
    assert fifth_string.octave == 4
    assert fifth_string.is_short is True
    assert fifth_string.start_fret == 5
