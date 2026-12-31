# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test Vocal Trainer curriculum and evidence-based progression."""

import pytest

from domain.vocal_progression import PASSING_SCORE, evaluate_vocal_assessment
from domain.vocal_training import (
    EXERCISE_CATALOGUE,
    FRESHMAN_EXERCISES,
    JUNIOR_EXERCISES,
    SENIOR_EXERCISES,
    SOPHOMORE_EXERCISES,
    VocalExerciseType,
    VocalistLevel,
    get_curriculum,
)


def scores_for(level, score=80.0):
    return {exercise: score for exercise in get_curriculum(level).required_exercises}


def test_curriculum_defines_all_four_academic_levels():
    assert tuple(get_curriculum(level).title for level in VocalistLevel) == (
        "Freshman Vocalist",
        "Sophomore Vocalist",
        "Junior Vocalist",
        "Senior Vocalist",
    )


def test_each_level_includes_all_previous_required_exercises():
    assert set(FRESHMAN_EXERCISES) < set(SOPHOMORE_EXERCISES)
    assert set(SOPHOMORE_EXERCISES) < set(JUNIOR_EXERCISES)
    assert set(JUNIOR_EXERCISES) < set(SENIOR_EXERCISES)


def test_every_curriculum_exercise_has_a_definition():
    all_exercises = set(SENIOR_EXERCISES)
    assert all_exercises == set(EXERCISE_CATALOGUE)
    assert all(EXERCISE_CATALOGUE[item].name for item in all_exercises)


def test_freshman_is_the_initial_unlocked_level():
    result = evaluate_vocal_assessment(
        VocalistLevel.FRESHMAN,
        scores_for(VocalistLevel.FRESHMAN),
    )
    assert result.unlocked_level == VocalistLevel.SOPHOMORE


def test_exactly_eighty_percent_passes():
    assert PASSING_SCORE == 80.0
    result = evaluate_vocal_assessment(
        VocalistLevel.FRESHMAN,
        scores_for(VocalistLevel.FRESHMAN, 80.0),
    )
    assert result.passed is True
    assert result.overall_score == 80.0


def test_score_below_eighty_does_not_unlock_next_level():
    result = evaluate_vocal_assessment(
        VocalistLevel.FRESHMAN,
        scores_for(VocalistLevel.FRESHMAN, 79.99),
    )
    assert result.passed is False
    assert result.unlocked_level == VocalistLevel.FRESHMAN


def test_all_required_exercises_must_be_completed():
    scores = scores_for(VocalistLevel.FRESHMAN)
    scores.pop(VocalExerciseType.SUSTAINED_NOTE)
    result = evaluate_vocal_assessment(VocalistLevel.FRESHMAN, scores)
    assert result.passed is False
    assert result.missing_exercises == (VocalExerciseType.SUSTAINED_NOTE,)


def test_extra_exercise_scores_do_not_change_assessment_average():
    scores = scores_for(VocalistLevel.FRESHMAN, 80.0)
    scores[VocalExerciseType.VIBRATO_CONTROL] = 0.0
    result = evaluate_vocal_assessment(VocalistLevel.FRESHMAN, scores)
    assert result.passed is True
    assert result.overall_score == 80.0


def test_cannot_assess_a_locked_level():
    with pytest.raises(ValueError, match="still locked"):
        evaluate_vocal_assessment(
            VocalistLevel.SOPHOMORE,
            scores_for(VocalistLevel.SOPHOMORE),
        )


def test_passing_higher_level_never_reduces_existing_unlock():
    result = evaluate_vocal_assessment(
        VocalistLevel.SOPHOMORE,
        scores_for(VocalistLevel.SOPHOMORE),
        unlocked_level=VocalistLevel.JUNIOR,
    )
    assert result.unlocked_level == VocalistLevel.JUNIOR


def test_senior_pass_does_not_create_a_nonexistent_level():
    result = evaluate_vocal_assessment(
        VocalistLevel.SENIOR,
        scores_for(VocalistLevel.SENIOR),
        unlocked_level=VocalistLevel.SENIOR,
    )
    assert result.passed is True
    assert result.unlocked_level == VocalistLevel.SENIOR


@pytest.mark.parametrize("score", [-0.1, 100.1, float("nan"), float("inf"), True])
def test_invalid_scores_are_rejected(score):
    scores = scores_for(VocalistLevel.FRESHMAN)
    scores[VocalExerciseType.PITCH_MATCHING] = score
    with pytest.raises(ValueError, match="percentages"):
        evaluate_vocal_assessment(VocalistLevel.FRESHMAN, scores)


def test_unknown_exercise_key_is_rejected():
    with pytest.raises(TypeError, match="Exercise score keys"):
        evaluate_vocal_assessment(VocalistLevel.FRESHMAN, {"pitch_matching": 90})


def test_invalid_level_type_is_rejected():
    with pytest.raises(TypeError, match="VocalistLevel"):
        get_curriculum(1)


def test_freshman_curriculum_includes_two_pitch_matching_before_scales():
    assert FRESHMAN_EXERCISES.index(VocalExerciseType.TWO_PITCH_MATCHING) < (
        FRESHMAN_EXERCISES.index(VocalExerciseType.SCALE_SINGING)
    )
    assert EXERCISE_CATALOGUE[VocalExerciseType.TWO_PITCH_MATCHING].name == (
        "Two-Pitch Matching"
    )
