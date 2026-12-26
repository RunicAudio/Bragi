# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Tests for the Trainer hint modal."""

from types import SimpleNamespace

from domain.instrument_definitions import (
    InstrumentType,
    get_standard_configuration,
)
from ui.components.fretboard_visualizer import FretboardVisualizer
from ui.components.modals.hint_modal import HintModal


def test_single_note_hint_map_shows_exact_target_note_and_string():
    configuration = get_standard_configuration(InstrumentType.GUITAR)
    modal = HintModal.__new__(HintModal)
    modal.app_state = SimpleNamespace(
        target_note_name="E4",
        target_midi_number=64,
        target_string_num=2,
        instrument_configuration=configuration,
    )

    content = modal._build_single_note_content()

    visualizer = next(
        control
        for control in content.controls
        if isinstance(control, FretboardVisualizer)
    )

    assert visualizer._target_midi_number == 64
    assert visualizer._target_string_number == 2
    assert visualizer._highlighted_pitch_classes == {4}
