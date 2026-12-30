# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Evaluate Vocal Trainer assessments independently of pitch analysis."""

from dataclasses import dataclass
import math
from collections.abc import Mapping

from domain.vocal_training import (
    VocalExerciseType,
    VocalistLevel,
    get_curriculum,
)


PASSING_SCORE = 80.0

# Keep all Vocal Trainer levels accessible while the curriculum is being tested.
# Set this to False when student testing is complete to restore earned unlocks.
TESTING_ACCESS_ENABLED = True



@dataclass(frozen=True)
class VocalAssessmentResult:
    """Outcome of evaluating the required exercises for one level."""

    level: VocalistLevel
    overall_score: float
    passed: bool
    missing_exercises: tuple[VocalExerciseType, ...]
    unlocked_level: VocalistLevel


def evaluate_vocal_assessment(
    level: VocalistLevel,
    exercise_scores: Mapping[VocalExerciseType, float],
    unlocked_level: VocalistLevel = VocalistLevel.FRESHMAN,
) -> VocalAssessmentResult:
    """Evaluate required exercise scores and unlock the next level on passing.

    Scores are percentages from 0 to 100. Required exercises are equally
    weighted. Every required exercise must have a score, and the mean must
    reach PASSING_SCORE. Extra exercise scores do not affect the assessment.
    """
    if not isinstance(level, VocalistLevel):
        raise TypeError("level must be a VocalistLevel")
    if not isinstance(unlocked_level, VocalistLevel):
        raise TypeError("unlocked_level must be a VocalistLevel")
    if level > unlocked_level:
        raise ValueError("Cannot assess a vocalist level that is still locked.")
    if not isinstance(exercise_scores, Mapping):
        raise TypeError("exercise_scores must be a mapping")

    for exercise_type, score in exercise_scores.items():
        if not isinstance(exercise_type, VocalExerciseType):
            raise TypeError("Exercise score keys must be VocalExerciseType values")
        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
            or not 0.0 <= score <= 100.0
        ):
            raise ValueError(
                "Exercise scores must be finite percentages from 0 to 100."
            )

    required = get_curriculum(level).required_exercises
    missing = tuple(item for item in required if item not in exercise_scores)

    if missing:
        overall_score = 0.0
        passed = False
    else:
        overall_score = sum(float(exercise_scores[item]) for item in required) / len(
            required
        )
        passed = overall_score >= PASSING_SCORE

    next_unlocked = unlocked_level
    if passed and level < VocalistLevel.SENIOR:
        next_unlocked = max(unlocked_level, VocalistLevel(level + 1))

    return VocalAssessmentResult(
        level=level,
        overall_score=overall_score,
        passed=passed,
        missing_exercises=missing,
        unlocked_level=next_unlocked,
    )
