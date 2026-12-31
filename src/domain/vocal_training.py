# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Define Vocal Trainer exercises and cumulative academic-level curricula."""

from dataclasses import dataclass
from enum import Enum, IntEnum


class VocalistLevel(IntEnum):
    """Academic progression levels in the Vocal Trainer."""

    FRESHMAN = 1
    SOPHOMORE = 2
    JUNIOR = 3
    SENIOR = 4


class VocalExerciseType(str, Enum):
    """Stable identifiers for vocal exercise categories."""

    PITCH_MATCHING = "pitch_matching"
    TWO_PITCH_MATCHING = "two_pitch_matching"
    SUSTAINED_NOTE = "sustained_note"
    SCALE_SINGING = "scale_singing"
    INTERVAL_SINGING = "interval_singing"
    ARPEGGIO_SINGING = "arpeggio_singing"
    PITCH_SLIDES = "pitch_slides"
    CHROMATIC_SCALES = "chromatic_scales"
    MELODIC_REPRODUCTION = "melodic_reproduction"
    VIBRATO_CONTROL = "vibrato_control"
    REGISTER_TRANSITIONS = "register_transitions"
    ADVANCED_MELODIC_REPRODUCTION = "advanced_melodic_reproduction"
    EXTENDED_ARPEGGIOS = "extended_arpeggios"
    EXPRESSIVE_PITCH_CONTROL = "expressive_pitch_control"


@dataclass(frozen=True)
class VocalExerciseDefinition:
    """Describe an exercise independently of its audio analysis."""

    exercise_type: VocalExerciseType
    name: str
    description: str


@dataclass(frozen=True)
class VocalLevelCurriculum:
    """Define the cumulative required skills for one vocalist level."""

    level: VocalistLevel
    title: str
    objective: str
    required_exercises: tuple[VocalExerciseType, ...]


EXERCISE_CATALOGUE = {
    VocalExerciseType.PITCH_MATCHING: VocalExerciseDefinition(
        VocalExerciseType.PITCH_MATCHING,
        "Pitch Matching",
        "Match a reference pitch accurately.",
    ),
    VocalExerciseType.TWO_PITCH_MATCHING: VocalExerciseDefinition(
        VocalExerciseType.TWO_PITCH_MATCHING,
        "Two-Pitch Matching",
        "Listen to two nearby reference pitches, then sing both in sequence.",
    ),
    VocalExerciseType.SUSTAINED_NOTE: VocalExerciseDefinition(
        VocalExerciseType.SUSTAINED_NOTE,
        "Sustained Notes",
        "Maintain a target pitch with consistent control.",
    ),
    VocalExerciseType.SCALE_SINGING: VocalExerciseDefinition(
        VocalExerciseType.SCALE_SINGING,
        "Scale Singing",
        "Sing simple ascending and descending scales.",
    ),
    VocalExerciseType.INTERVAL_SINGING: VocalExerciseDefinition(
        VocalExerciseType.INTERVAL_SINGING,
        "Interval Singing",
        "Reproduce melodic intervals from a reference pitch.",
    ),
    VocalExerciseType.ARPEGGIO_SINGING: VocalExerciseDefinition(
        VocalExerciseType.ARPEGGIO_SINGING,
        "Arpeggio Singing",
        "Sing chord tones in sequence.",
    ),
    VocalExerciseType.PITCH_SLIDES: VocalExerciseDefinition(
        VocalExerciseType.PITCH_SLIDES,
        "Pitch Slides",
        "Move between pitches with controlled transitions.",
    ),
    VocalExerciseType.CHROMATIC_SCALES: VocalExerciseDefinition(
        VocalExerciseType.CHROMATIC_SCALES,
        "Chromatic Scales",
        "Sing chromatic passages with accurate semitone movement.",
    ),
    VocalExerciseType.MELODIC_REPRODUCTION: VocalExerciseDefinition(
        VocalExerciseType.MELODIC_REPRODUCTION,
        "Melodic Reproduction",
        "Listen to and reproduce short melodic phrases.",
    ),
    VocalExerciseType.VIBRATO_CONTROL: VocalExerciseDefinition(
        VocalExerciseType.VIBRATO_CONTROL,
        "Vibrato Control",
        "Develop intentional and consistent pitch modulation.",
    ),
    VocalExerciseType.REGISTER_TRANSITIONS: VocalExerciseDefinition(
        VocalExerciseType.REGISTER_TRANSITIONS,
        "Register Transitions",
        "Navigate pitch transitions across vocal registers.",
    ),
    VocalExerciseType.ADVANCED_MELODIC_REPRODUCTION: VocalExerciseDefinition(
        VocalExerciseType.ADVANCED_MELODIC_REPRODUCTION,
        "Advanced Melodic Reproduction",
        "Reproduce longer and more complex melodic phrases.",
    ),
    VocalExerciseType.EXTENDED_ARPEGGIOS: VocalExerciseDefinition(
        VocalExerciseType.EXTENDED_ARPEGGIOS,
        "Extended Arpeggios",
        "Sing extended chord-tone sequences across a wider range.",
    ),
    VocalExerciseType.EXPRESSIVE_PITCH_CONTROL: VocalExerciseDefinition(
        VocalExerciseType.EXPRESSIVE_PITCH_CONTROL,
        "Expressive Pitch Control",
        "Combine accurate pitch, controlled slides, and intentional phrasing.",
    ),
}


FRESHMAN_EXERCISES = (
    VocalExerciseType.PITCH_MATCHING,
    VocalExerciseType.SUSTAINED_NOTE,
    VocalExerciseType.TWO_PITCH_MATCHING,
    VocalExerciseType.SCALE_SINGING,
)

SOPHOMORE_EXERCISES = FRESHMAN_EXERCISES + (
    VocalExerciseType.INTERVAL_SINGING,
    VocalExerciseType.ARPEGGIO_SINGING,
    VocalExerciseType.PITCH_SLIDES,
)

JUNIOR_EXERCISES = SOPHOMORE_EXERCISES + (
    VocalExerciseType.CHROMATIC_SCALES,
    VocalExerciseType.MELODIC_REPRODUCTION,
    VocalExerciseType.VIBRATO_CONTROL,
)

SENIOR_EXERCISES = JUNIOR_EXERCISES + (
    VocalExerciseType.REGISTER_TRANSITIONS,
    VocalExerciseType.ADVANCED_MELODIC_REPRODUCTION,
    VocalExerciseType.EXTENDED_ARPEGGIOS,
    VocalExerciseType.EXPRESSIVE_PITCH_CONTROL,
)


VOCAL_CURRICULUM = {
    VocalistLevel.FRESHMAN: VocalLevelCurriculum(
        VocalistLevel.FRESHMAN,
        "Freshman Vocalist",
        "Build pitch accuracy and sustained control before progressing to simple melodic patterns.",
        FRESHMAN_EXERCISES,
    ),
    VocalistLevel.SOPHOMORE: VocalLevelCurriculum(
        VocalistLevel.SOPHOMORE,
        "Sophomore Vocalist",
        "Develop interval accuracy, arpeggios, and controlled pitch transitions.",
        SOPHOMORE_EXERCISES,
    ),
    VocalistLevel.JUNIOR: VocalLevelCurriculum(
        VocalistLevel.JUNIOR,
        "Junior Vocalist",
        "Build advanced pitch flexibility, chromatic accuracy, and melodic independence.",
        JUNIOR_EXERCISES,
    ),
    VocalistLevel.SENIOR: VocalLevelCurriculum(
        VocalistLevel.SENIOR,
        "Senior Vocalist",
        "Demonstrate advanced control across registers, extended patterns, and expressive phrases.",
        SENIOR_EXERCISES,
    ),
}


def get_curriculum(level: VocalistLevel) -> VocalLevelCurriculum:
    """Return the curriculum for a validated vocalist level."""
    if not isinstance(level, VocalistLevel):
        raise TypeError("level must be a VocalistLevel")
    return VOCAL_CURRICULUM[level]
