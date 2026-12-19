# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
import pytest

from domain.tuner_smoothing import TunerPitchSmoother


def test_first_reading_is_returned_without_smoothing():
    smoother = TunerPitchSmoother()

    result = smoother.update(64, 8.0, 1.0)

    assert result == 8.0


def test_repeated_readings_are_smoothed():
    smoother = TunerPitchSmoother(time_constant=0.18)

    smoother.update(64, 0.0, 1.0)
    result = smoother.update(64, 10.0, 1.05)

    assert 0.0 < result < 10.0


def test_smoothing_converges_toward_stable_pitch():
    smoother = TunerPitchSmoother(time_constant=0.18)

    smoother.update(64, 0.0, 1.0)

    result = smoother.update(64, 10.0, 2.0)

    assert result > 9.0
    assert result < 10.0


def test_note_change_resets_smoothing_immediately():
    smoother = TunerPitchSmoother()

    smoother.update(64, 10.0, 1.0)
    result = smoother.update(69, -3.0, 1.05)

    assert result == -3.0


def test_reset_clears_previous_smoothing_state():
    smoother = TunerPitchSmoother()

    smoother.update(64, 10.0, 1.0)
    smoother.reset()

    result = smoother.update(64, -5.0, 2.0)

    assert result == -5.0


def test_zero_elapsed_time_does_not_change_filtered_value():
    smoother = TunerPitchSmoother()

    smoother.update(64, 0.0, 1.0)
    result = smoother.update(64, 10.0, 1.0)

    assert result == 0.0


def test_invalid_time_constant_is_rejected():
    with pytest.raises(ValueError):
        TunerPitchSmoother(time_constant=0.0)

    with pytest.raises(ValueError):
        TunerPitchSmoother(time_constant=-0.1)
