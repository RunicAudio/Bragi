# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Test the Vocal Trainer curriculum selection interface."""

import flet as ft

from domain.vocal_progression import PASSING_SCORE
from domain.vocal_training import (
    FRESHMAN_EXERCISES,
    VocalistLevel,
    get_curriculum,
)
from ui.views.vocal_trainer_view import VocalTrainerView


def test_vocal_trainer_starts_at_freshman_level():
    view = VocalTrainerView()
    assert view.selected_level == VocalistLevel.FRESHMAN
    assert view.unlocked_level == VocalistLevel.FRESHMAN


def test_vocal_trainer_displays_all_four_level_cards():
    view = VocalTrainerView()
    assert len(view.level_selector.controls) == 4
    titles = [card.content.controls[0].value for card in view.level_selector.controls]
    assert titles == [
        "Freshman Vocalist",
        "Sophomore Vocalist",
        "Junior Vocalist",
        "Senior Vocalist",
    ]


def test_only_freshman_is_available_initially():
    view = VocalTrainerView()
    cards = view.level_selector.controls
    buttons = [card.content.controls[2] for card in cards]
    assert buttons[0].disabled is False
    assert all(button.disabled for button in buttons[1:])


def test_freshman_curriculum_lists_all_required_exercises():
    view = VocalTrainerView()
    names = [
        control.content.controls[0].value
        for control in view.curriculum_content.controls
        if isinstance(control, ft.Container)
    ]
    expected = [
        "Pitch Matching",
        "Sustained Notes",
        "Scale Singing",
    ]
    assert names == expected
    assert len(names) == len(
        get_curriculum(VocalistLevel.FRESHMAN).required_exercises
    )



def test_freshman_workspace_exposes_each_required_exercise():
    view = VocalTrainerView()
    assert set(view.exercise_buttons) == set(FRESHMAN_EXERCISES)
    assert set(view.exercise_score_labels) == set(FRESHMAN_EXERCISES)
    assert view.finish_button.disabled
    assert view.cancel_button.disabled


def test_exercise_controls_follow_playback_and_recording_states():
    view = VocalTrainerView()

    view._set_exercise_controls(active=True, recording=False)
    assert all(button.disabled for button in view.exercise_buttons.values())
    assert view.finish_button.disabled
    assert view.cancel_button.disabled is False

    view._set_exercise_controls(active=True, recording=True)
    assert view.finish_button.disabled is False
    assert view.cancel_button.disabled is False

    view._set_exercise_controls(active=False, recording=False)
    assert all(not button.disabled for button in view.exercise_buttons.values())
    assert view.finish_button.disabled
    assert view.cancel_button.disabled


def test_locked_level_cannot_be_selected():
    view = VocalTrainerView()
    view._select_level(VocalistLevel.SENIOR)
    assert view.selected_level == VocalistLevel.FRESHMAN


def test_available_level_can_be_selected():
    view = VocalTrainerView()
    view.unlocked_level = VocalistLevel.SOPHOMORE
    view._select_level(VocalistLevel.SOPHOMORE)
    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert len(view.curriculum_content.controls) > 0
    assert view.exercise_workspace.visible is False
    view._select_level(VocalistLevel.FRESHMAN)
    assert view.exercise_workspace.visible is True


def test_view_uses_the_progression_passing_threshold():
    view = VocalTrainerView()
    assessment_text = view.curriculum_content.controls[2].value
    assert assessment_text == (
        f"Level assessment: {PASSING_SCORE:.0f}% overall required to advance."
    )
