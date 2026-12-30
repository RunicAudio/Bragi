# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
import pytest

from domain.pitch_data import LivePitch
from domain.pitch_tolerance import is_trainer_note_acceptable


@pytest.mark.parametrize(
    "cents, expected",
    [
        (0.0, True),
        (10.0, True),
        (11.0, True),
        (12.0, True),
        (-12.0, True),
        (-11.0, True),
        (-10.0, True),
        (12.01, False),
        (-12.01, False),
        (13.0, False),
        (-13.0, False),
    ],
)
def test_single_note_trainer_pitch_tolerance(cents, expected):
    pitch = LivePitch(
        midi_number=64,
        cents_deviation=cents,
        is_silent=False,
    )

    assert is_trainer_note_acceptable(pitch, 64) is expected


def test_single_note_rejects_wrong_midi_number():
    pitch = LivePitch(
        midi_number=65,
        cents_deviation=0.0,
        is_silent=False,
    )

    assert is_trainer_note_acceptable(pitch, 64) is False


def test_single_note_rejects_silence():
    pitch = LivePitch(
        midi_number=64,
        cents_deviation=0.0,
        is_silent=True,
    )

    assert is_trainer_note_acceptable(pitch, 64) is False
