# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/domain/ear_training_engine.py
=================================
Core data structures and curriculum definitions for Ear Training.

This module is independent of the UI and audio playback systems.
"""
import re
import random

from dataclasses import dataclass, replace
from enum import Enum, IntEnum
from typing import Optional, Tuple


# ---------------------------------------------------------------------------
# Curriculum
# ---------------------------------------------------------------------------

class EarTrainingLevel(IntEnum):
    FOUNDATIONS = 1
    INTERMEDIATE = 2
    ADVANCED = 3
    ACTIVE_RECALL = 4


class ExerciseType(str, Enum):
    SINGLE_NOTE = "single_note"
    MELODIC_INTERVAL = "melodic_interval"
    HARMONIC_INTERVAL = "harmonic_interval"
    CHORD_QUALITY = "chord_quality"
    CHORD_ARPEGGIO = "chord_arpeggio"
    NOTE_IDENTIFICATION = "note_identification"
    INTERVAL_IDENTIFICATION = "interval_identification"
    CHORD_IDENTIFICATION = "chord_identification"
    CHORD_INVERSION = "chord_inversion"
    COMPOUND_INTERVAL = "compound_interval"


# ---------------------------------------------------------------------------
# Interval definitions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IntervalDefinition:
    """
    Defines an interval independently of its starting pitch.

    semitones:
        Distance between the two notes.

    diatonic_number:
        Diatonic interval number where applicable.
        Tritones are ambiguous enharmonically, so this is None.

    aliases:
        Alternative names accepted during answer validation.
    """

    interval_id: str
    name: str
    semitones: int
    diatonic_number: Optional[int]
    aliases: Tuple[str, ...] = ()


# Complete interval catalogue within one octave.
INTERVAL_CATALOGUE = {
    "unison": IntervalDefinition(
        interval_id="unison",
        name="Perfect Unison",
        semitones=0,
        diatonic_number=1,
        aliases=("unison", "perfect unison"),
    ),
    "minor_second": IntervalDefinition(
        interval_id="minor_second",
        name="Minor Second",
        semitones=1,
        diatonic_number=2,
        aliases=("minor second", "flat second", "semitone"),
    ),
    "major_second": IntervalDefinition(
        interval_id="major_second",
        name="Major Second",
        semitones=2,
        diatonic_number=2,
        aliases=("major second", "whole tone", "whole step"),
    ),
    "minor_third": IntervalDefinition(
        interval_id="minor_third",
        name="Minor Third",
        semitones=3,
        diatonic_number=3,
        aliases=("minor third",),
    ),
    "major_third": IntervalDefinition(
        interval_id="major_third",
        name="Major Third",
        semitones=4,
        diatonic_number=3,
        aliases=("major third",),
    ),
    "perfect_fourth": IntervalDefinition(
        interval_id="perfect_fourth",
        name="Perfect Fourth",
        semitones=5,
        diatonic_number=4,
        aliases=("perfect fourth",),
    ),
    "tritone": IntervalDefinition(
        interval_id="tritone",
        name="Tritone",
        semitones=6,
        diatonic_number=None,
        aliases=("tritone", "augmented fourth", "diminished fifth"),
    ),
    "perfect_fifth": IntervalDefinition(
        interval_id="perfect_fifth",
        name="Perfect Fifth",
        semitones=7,
        diatonic_number=5,
        aliases=("perfect fifth",),
    ),
    "minor_sixth": IntervalDefinition(
        interval_id="minor_sixth",
        name="Minor Sixth",
        semitones=8,
        diatonic_number=6,
        aliases=("minor sixth",),
    ),
    "major_sixth": IntervalDefinition(
        interval_id="major_sixth",
        name="Major Sixth",
        semitones=9,
        diatonic_number=6,
        aliases=("major sixth",),
    ),
    "minor_seventh": IntervalDefinition(
        interval_id="minor_seventh",
        name="Minor Seventh",
        semitones=10,
        diatonic_number=7,
        aliases=("minor seventh",),
    ),
    "major_seventh": IntervalDefinition(
        interval_id="major_seventh",
        name="Major Seventh",
        semitones=11,
        diatonic_number=7,
        aliases=("major seventh",),
    ),
    "octave": IntervalDefinition(
        interval_id="octave",
        name="Perfect Octave",
        semitones=12,
        diatonic_number=8,
        aliases=("octave", "perfect octave"),
    ),
}

# Compound intervals spanning more than one octave.
COMPOUND_INTERVAL_CATALOGUE = {
    "minor_ninth": IntervalDefinition(
        interval_id="minor_ninth",
        name="Minor Ninth",
        semitones=13,
        diatonic_number=9,
        aliases=("minor ninth", "m9"),
    ),
    "major_ninth": IntervalDefinition(
        interval_id="major_ninth",
        name="Major Ninth",
        semitones=14,
        diatonic_number=9,
        aliases=("major ninth", "M9"),
    ),
    "minor_tenth": IntervalDefinition(
        interval_id="minor_tenth",
        name="Minor Tenth",
        semitones=15,
        diatonic_number=10,
        aliases=("minor tenth", "m10"),
    ),
    "major_tenth": IntervalDefinition(
        interval_id="major_tenth",
        name="Major Tenth",
        semitones=16,
        diatonic_number=10,
        aliases=("major tenth", "M10"),
    ),
    "perfect_eleventh": IntervalDefinition(
        interval_id="perfect_eleventh",
        name="Perfect Eleventh",
        semitones=17,
        diatonic_number=11,
        aliases=("perfect eleventh", "P11"),
    ),
    "augmented_eleventh": IntervalDefinition(
        interval_id="augmented_eleventh",
        name="Augmented Eleventh",
        semitones=18,
        diatonic_number=11,
        aliases=("augmented eleventh", "A11"),
    ),
    "perfect_twelfth": IntervalDefinition(
        interval_id="perfect_twelfth",
        name="Perfect Twelfth",
        semitones=19,
        diatonic_number=12,
        aliases=("perfect twelfth", "P12"),
    ),
    "minor_thirteenth": IntervalDefinition(
        interval_id="minor_thirteenth",
        name="Minor Thirteenth",
        semitones=20,
        diatonic_number=13,
        aliases=("minor thirteenth", "m13"),
    ),
    "major_thirteenth": IntervalDefinition(
        interval_id="major_thirteenth",
        name="Major Thirteenth",
        semitones=21,
        diatonic_number=13,
        aliases=("major thirteenth", "M13"),
    ),
    "minor_fourteenth": IntervalDefinition(
        interval_id="minor_fourteenth",
        name="Minor Fourteenth",
        semitones=22,
        diatonic_number=14,
        aliases=("minor fourteenth", "m14"),
    ),
    "major_fourteenth": IntervalDefinition(
        interval_id="major_fourteenth",
        name="Major Fourteenth",
        semitones=23,
        diatonic_number=14,
        aliases=("major fourteenth", "M14"),
    ),
    "perfect_fifteenth": IntervalDefinition(
        interval_id="perfect_fifteenth",
        name="Perfect Fifteenth",
        semitones=24,
        diatonic_number=15,
        aliases=("perfect fifteenth", "P15", "double octave"),
    ),
}

# Level 1 deliberately limits the interval vocabulary.
LEVEL_1_INTERVALS = (
    "unison",
    "minor_second",
    "major_second",
    "minor_third",
    "major_third",
    "perfect_fourth",
    "perfect_fifth",
    "octave",
)


# Level 2 introduces every remaining interval within the octave.
LEVEL_2_INTERVALS = tuple(INTERVAL_CATALOGUE.keys())


def get_intervals_for_level(
    level: EarTrainingLevel,
) -> Tuple[IntervalDefinition, ...]:
    """
    Return the interval definitions available at a curriculum level.

    Levels 3 and 4 use the complete interval vocabulary.
    Compound intervals are handled separately by the advanced engine.
    """

    if level == EarTrainingLevel.FOUNDATIONS:
        interval_ids = LEVEL_1_INTERVALS
    elif level in (
        EarTrainingLevel.INTERMEDIATE,
        EarTrainingLevel.ADVANCED,
        EarTrainingLevel.ACTIVE_RECALL,
    ):
        interval_ids = LEVEL_2_INTERVALS
    else:
        raise ValueError(f"Unsupported Ear Training level: {level}")

    return tuple(
        INTERVAL_CATALOGUE[interval_id]
        for interval_id in interval_ids
    )

def get_compound_intervals() -> Tuple[IntervalDefinition, ...]:
    """Return all supported compound interval definitions."""

    return tuple(COMPOUND_INTERVAL_CATALOGUE.values())


# ---------------------------------------------------------------------------
# Question model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EarTrainingQuestion:
    """
    Represents one generated Ear Training question.

    midi_notes:
        Actual MIDI notes used for audio playback.
        One note for pitch identification, two for intervals,
        and three or more for chords.

    target_answer:
        Canonical answer used internally for validation and analytics.

    answer_options:
        Available choices for multiple-choice exercises.
        Empty for active-recall exercises.
    """

    level: EarTrainingLevel
    exercise_type: ExerciseType
    prompt: str
    target_answer: str
    midi_notes: Tuple[int, ...]
    answer_options: Tuple[str, ...] = ()
    starting_note: Optional[int] = None
    interval_id: Optional[str] = None
    chord_quality: Optional[str] = None
    chord_root: Optional[str] = None
    inversion: Optional[int] = None
    voicing: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.level, EarTrainingLevel):
            raise TypeError("level must be an EarTrainingLevel")

        if not isinstance(self.exercise_type, ExerciseType):
            raise TypeError("exercise_type must be an ExerciseType")

        if not self.prompt.strip():
            raise ValueError("Question prompt cannot be empty")

        if not self.target_answer.strip():
            raise ValueError("Target answer cannot be empty")

        if not self.midi_notes:
            raise ValueError("A question must contain at least one MIDI note")

        for midi_number in self.midi_notes:
            if (
                isinstance(midi_number, bool)
                or not isinstance(midi_number, int)
                or not 21 <= midi_number <= 108
            ):
                raise ValueError(
                    "MIDI notes must be integers within the piano range "
                    "(21–108)"
                )

        if self.answer_options and self.target_answer not in self.answer_options:
            raise ValueError(
                "The target answer must appear in the answer options"
            )

        if self.inversion is not None and (
            isinstance(self.inversion, bool)
            or not isinstance(self.inversion, int)
            or self.inversion < 0
        ):
            raise ValueError("Inversion must be a non-negative integer")

# ---------------------------------------------------------------------------
# Question generation
# ---------------------------------------------------------------------------

CHROMATIC_NOTE_NAMES = (
    "C", "C#", "D", "D#", "E", "F",
    "F#", "G", "G#", "A", "A#", "B",
)

CHORD_QUALITIES_BY_LEVEL = {
    EarTrainingLevel.FOUNDATIONS: (
        "Major",
        "Minor",
        "Diminished",
        "Sus4",
    ),
    EarTrainingLevel.INTERMEDIATE: (
        "Major",
        "Minor",
        "Diminished",
        "Sus4",
        "Sus2",
        "Dominant 7th",
        "Major 7th",
        "Minor 7th",
    ),
}

CHORD_INTERVALS = {
    "Major": (0, 4, 7),
    "Minor": (0, 3, 7),
    "Diminished": (0, 3, 6),
    "Sus4": (0, 5, 7),
    "Sus2": (0, 2, 7),
    "Dominant 7th": (0, 4, 7, 10),
    "Major 7th": (0, 4, 7, 11),
    "Minor 7th": (0, 3, 7, 10),
}

def build_piano_chord_voicing(
    root_midi: int,
    quality: str,
    inversion: int = 0,
) -> Tuple[int, ...]:
    """Build a practical two-hand piano voicing around a treble-clef root.

    root_midi is the chord root in octave 4 (MIDI 60–71). The left hand
    supplies the inversion bass and a supporting chord tone; the right hand
    plays the chord in root position with the root doubled one octave above.
    """
    if quality not in CHORD_INTERVALS:
        raise ValueError(f"Unsupported chord quality: {quality}")
    if not isinstance(root_midi, int) or isinstance(root_midi, bool) or not 60 <= root_midi <= 71:
        raise ValueError("The treble-clef chord root must be in MIDI 60–71.")
    if not isinstance(inversion, int) or isinstance(inversion, bool) or inversion not in range(3):
        raise ValueError("Triad inversion must be 0, 1, or 2.")

    intervals = CHORD_INTERVALS[quality]
    if len(intervals) < 3:
        raise ValueError("A piano voicing requires at least three chord tones.")

    root, third, fifth = (root_midi + intervals[index] for index in range(3))
    bass_pairs = (
        (root - 24, fifth - 24),
        (third - 24, fifth - 24),
        (fifth - 24, root - 12),
    )
    left_hand = bass_pairs[inversion]
    right_hand = tuple(root_midi + interval for interval in intervals) + (root_midi + 12,)
    return tuple(sorted((*left_hand, *right_hand)))


def build_piano_arpeggio(
    root_midi: int,
    quality: str,
    inversion: int = 0,
    descending: bool = False,
) -> Tuple[int, ...]:
    """Return a two-hand chord voicing as a playable ascending/descending run."""
    notes = build_piano_chord_voicing(root_midi, quality, inversion)
    if descending:
        return tuple(reversed(notes))
    return notes


LEVEL_EXERCISES = {
    EarTrainingLevel.FOUNDATIONS: (
        ExerciseType.SINGLE_NOTE,
        ExerciseType.MELODIC_INTERVAL,
        ExerciseType.CHORD_QUALITY,
    ),
    EarTrainingLevel.INTERMEDIATE: (
        ExerciseType.SINGLE_NOTE,
        ExerciseType.MELODIC_INTERVAL,
        ExerciseType.HARMONIC_INTERVAL,
        ExerciseType.CHORD_QUALITY,
        ExerciseType.CHORD_ARPEGGIO,
    ),
    EarTrainingLevel.ADVANCED: (
        ExerciseType.NOTE_IDENTIFICATION,
        ExerciseType.INTERVAL_IDENTIFICATION,
        ExerciseType.CHORD_IDENTIFICATION,
        ExerciseType.CHORD_INVERSION,
        ExerciseType.CHORD_ARPEGGIO,
        ExerciseType.COMPOUND_INTERVAL,
    ),
    EarTrainingLevel.ACTIVE_RECALL: (
        ExerciseType.NOTE_IDENTIFICATION,
        ExerciseType.INTERVAL_IDENTIFICATION,
        ExerciseType.CHORD_IDENTIFICATION,
        ExerciseType.CHORD_INVERSION,
        ExerciseType.CHORD_ARPEGGIO,
        ExerciseType.COMPOUND_INTERVAL,
),
}

class EarTrainingQuestionGenerator:
    """
    Generates curriculum-controlled Ear Training questions.

    Randomness can be injected for deterministic testing.
    All generated pitches remain within MIDI 21–108.
    """

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self.rng = rng or random.Random()

    @staticmethod
    def _note_name(midi_number: int) -> str:
        """Convert a MIDI number into a note name including its octave."""

        from domain.music_theory import MusicTheory

        return MusicTheory.midi_number_to_note_name(midi_number)

    @staticmethod
    def _pitch_class_name(midi_number: int) -> str:
        """Return the chromatic note name without its octave."""

        return CHROMATIC_NOTE_NAMES[midi_number % 12]

    def generate(
        self,
        level: EarTrainingLevel,
        exercise_type: Optional[ExerciseType] = None,
    ) -> EarTrainingQuestion:
        """Generate a random question appropriate for the selected level."""

        if not isinstance(level, EarTrainingLevel):
            raise TypeError("level must be an EarTrainingLevel")

        available_exercises = LEVEL_EXERCISES.get(level)

        if available_exercises is None:
            raise ValueError(
                f"Question generation is not implemented for level {level.value}"
            )

        if exercise_type is None:
            exercise_type = self.rng.choice(available_exercises)
        elif exercise_type not in available_exercises:
            raise ValueError(
                f"{exercise_type.value} is not available at level {level.value}"
            )

        generators = {
            ExerciseType.SINGLE_NOTE: self._generate_single_note,
            ExerciseType.MELODIC_INTERVAL: self._generate_melodic_interval,
            ExerciseType.HARMONIC_INTERVAL: self._generate_harmonic_interval,
            ExerciseType.INTERVAL_IDENTIFICATION: self._generate_interval_identification,
            ExerciseType.CHORD_QUALITY: self._generate_chord_quality,
            ExerciseType.NOTE_IDENTIFICATION: self._generate_note_identification,
            ExerciseType.CHORD_IDENTIFICATION: self._generate_chord_identification,
            ExerciseType.CHORD_INVERSION: self._generate_chord_inversion,
            ExerciseType.CHORD_ARPEGGIO: self._generate_chord_arpeggio,
            ExerciseType.COMPOUND_INTERVAL: self._generate_compound_interval,
        }

        return generators[exercise_type](level)

    def limit_answer_options(
        self,
        question: EarTrainingQuestion,
        max_options: int = 4,
    ) -> EarTrainingQuestion:
        """Return a question copy with a reduced set of answer options."""

        if len(question.answer_options) <= max_options:
            return question

        if question.target_answer not in question.answer_options:
            raise ValueError("Target answer must be included in answer options.")

        distractors = tuple(
            option
            for option in question.answer_options
            if option != question.target_answer
        )

        selected_distractors = self.rng.sample(
            distractors,
            max_options - 1,
        )

        options = [
            question.target_answer,
            *selected_distractors,
        ]

        self.rng.shuffle(options)

        return replace(
            question,
            answer_options=tuple(options),
        )

    def _generate_single_note(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate a single-note identification question."""

        midi_number = self.rng.randint(36, 96)

        if level == EarTrainingLevel.FOUNDATIONS:
            target = self._pitch_class_name(midi_number)
            options = CHROMATIC_NOTE_NAMES
            prompt = "Identify the pitch."
        else:
            target = self._note_name(midi_number)

            octave_start = (midi_number // 12) * 12
            octave_notes = tuple(
                octave_start + offset
                for offset in range(12)
                if 21 <= octave_start + offset <= 108
            )

            options = tuple(
                self._note_name(note)
                for note in octave_notes
            )
            prompt = "Identify the exact note, including its octave."

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.SINGLE_NOTE,
            prompt=prompt,
            target_answer=target,
            midi_notes=(midi_number,),
            answer_options=options,
            starting_note=midi_number,
        )

    def _generate_note_identification(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate an advanced exact-note identification question."""

        midi_number = self.rng.randint(21, 108)
        target = self._note_name(midi_number)

        available_notes = [
            note
            for note in range(21, 109)
            if note != midi_number
        ]

        if level == EarTrainingLevel.ACTIVE_RECALL:
            options = ()
        else:
            distractors = self.rng.sample(available_notes, 7)

            options = [
                self._note_name(note)
                for note in distractors
            ]

            options.append(target)
            self.rng.shuffle(options)

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.NOTE_IDENTIFICATION,
            prompt="Identify the exact note, including its octave.",
            target_answer=target,
            midi_notes=(midi_number,),
            answer_options=tuple(options),
            starting_note=midi_number,
        )

    def _generate_interval_identification(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate an advanced interval and starting-note identification question."""

        intervals = get_intervals_for_level(EarTrainingLevel.INTERMEDIATE)
        interval = self.rng.choice(intervals)
        ascending = self.rng.choice((True, False))

        if ascending:
            starting_note = self.rng.randint(
                36,
                96 - interval.semitones,
            )
            second_note = starting_note + interval.semitones
        else:
            starting_note = self.rng.randint(
                36 + interval.semitones,
                96,
            )
            second_note = starting_note - interval.semitones

        starting_note_name = self._note_name(starting_note)
        target = f"{starting_note_name} - {interval.name}"

        # Build distinct distractors using valid piano-range pitches.
        if level == EarTrainingLevel.ACTIVE_RECALL:
            options = ()
        else:
            distractors = {
                f"{self._note_name(note)} - {candidate_interval.name}"
                for note in range(36, 97)
                for candidate_interval in intervals
                if (
                    note + candidate_interval.semitones <= 96
                    or note - candidate_interval.semitones >= 36
                )
                and (
                    note != starting_note
                    or candidate_interval.interval_id != interval.interval_id
                )
            }

            options = self.rng.sample(sorted(distractors), 7)
            options.append(target)
            self.rng.shuffle(options)

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.INTERVAL_IDENTIFICATION,
            prompt=(
                "Identify the starting note and ascending interval."
                if ascending
                else "Identify the starting note and descending interval."
            ),
            target_answer=target,
            midi_notes=(starting_note, second_note),
            answer_options=tuple(options),
            starting_note=starting_note,
            interval_id=interval.interval_id,
        )

    def _generate_melodic_interval(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate an ascending or descending melodic interval."""

        interval = self.rng.choice(get_intervals_for_level(level))
        ascending = self.rng.choice((True, False))

        if ascending:
            starting_note = self.rng.randint(
                36,
                96 - interval.semitones,
            )
            second_note = starting_note + interval.semitones
        else:
            starting_note = self.rng.randint(
                36 + interval.semitones,
                96,
            )
            second_note = starting_note - interval.semitones

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.MELODIC_INTERVAL,
            prompt=(
                "Identify the ascending interval."
                if ascending
                else "Identify the descending interval."
            ),
            target_answer=interval.name,
            midi_notes=(starting_note, second_note),
            answer_options=tuple(
                item.name for item in get_intervals_for_level(level)
            ),
            starting_note=starting_note,
            interval_id=interval.interval_id,
        )

    def _generate_harmonic_interval(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate two simultaneously played notes."""

        interval = self.rng.choice(get_intervals_for_level(level))

        starting_note = self.rng.randint(
            36,
            96 - interval.semitones,
        )
        second_note = starting_note + interval.semitones

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.HARMONIC_INTERVAL,
            prompt="Identify the harmonic interval.",
            target_answer=interval.name,
            midi_notes=(starting_note, second_note),
            answer_options=tuple(
                item.name for item in get_intervals_for_level(level)
            ),
            starting_note=starting_note,
            interval_id=interval.interval_id,
        )

    def _generate_compound_interval(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate an ascending or descending compound interval."""

        interval = self.rng.choice(get_compound_intervals())
        ascending = self.rng.choice((True, False))

        if ascending:
            starting_note = self.rng.randint(
                36,
                96 - interval.semitones,
            )
            second_note = starting_note + interval.semitones
        else:
            starting_note = self.rng.randint(
                36 + interval.semitones,
                96,
            )
            second_note = starting_note - interval.semitones

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.COMPOUND_INTERVAL,
            prompt=(
                "Identify the ascending compound interval."
                if ascending
                else "Identify the descending compound interval."
            ),
            target_answer=interval.name,
            midi_notes=(starting_note, second_note),
            answer_options=(
                ()
                if level == EarTrainingLevel.ACTIVE_RECALL
                else tuple(
                    item.name for item in get_compound_intervals()
                )
            ),
            starting_note=starting_note,
            interval_id=interval.interval_id,
        )

    def _generate_chord_quality(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate a root-position chord-quality identification question."""

        qualities = CHORD_QUALITIES_BY_LEVEL[level]
        quality = self.rng.choice(qualities)

        root_midi = self.rng.randint(60, 71)
        root_name = self._pitch_class_name(root_midi)
        midi_notes = build_piano_chord_voicing(root_midi, quality)

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.CHORD_QUALITY,
            prompt="Identify the chord quality.",
            target_answer=quality,
            midi_notes=midi_notes,
            answer_options=qualities,
            starting_note=root_midi,
            chord_quality=quality,
            chord_root=root_name,
        )

    def _generate_chord_identification(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate a chord root and quality identification question."""

        qualities = CHORD_QUALITIES_BY_LEVEL[
            EarTrainingLevel.INTERMEDIATE
        ]

        root_midi = self.rng.randint(60, 71)
        root_name = self._pitch_class_name(root_midi)
        quality = self.rng.choice(qualities)
        voicing = "Two-hand root position"
        midi_notes = build_piano_chord_voicing(root_midi, quality)

        target_answer = f"{root_name} - {quality}"

        if level == EarTrainingLevel.ACTIVE_RECALL:
            answer_options = []
        else:
            answer_options = [target_answer]

            while len(answer_options) < 8:
                distractor_root = self._pitch_class_name(
                    self.rng.randint(36, 72)
                )
                distractor_quality = self.rng.choice(qualities)

                distractor = (
                    f"{distractor_root} - {distractor_quality}"
                )

                if distractor not in answer_options:
                    answer_options.append(distractor)

            self.rng.shuffle(answer_options)

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.CHORD_IDENTIFICATION,
            prompt="Identify the chord root and quality.",
            target_answer=target_answer,
            midi_notes=midi_notes,
            answer_options=tuple(answer_options),
            starting_note=root_midi,
            chord_quality=quality,
            chord_root=root_name,
            voicing=voicing,
        )

    def _generate_chord_arpeggio(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate a two-hand keyboard arpeggio for chord-quality practice."""
        qualities = CHORD_QUALITIES_BY_LEVEL.get(
            level, CHORD_QUALITIES_BY_LEVEL[EarTrainingLevel.INTERMEDIATE]
        )
        quality = self.rng.choice(qualities)
        root_midi = self.rng.randint(60, 71)
        descending = self.rng.choice((False, True))
        direction = "Descending" if descending else "Ascending"
        midi_notes = build_piano_arpeggio(
            root_midi, quality, descending=descending
        )
        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.CHORD_ARPEGGIO,
            prompt=f"Identify the chord quality from the {direction.lower()} arpeggio.",
            target_answer=quality,
            midi_notes=midi_notes,
            answer_options=(
                ()
                if level == EarTrainingLevel.ACTIVE_RECALL
                else qualities
            ),
            starting_note=root_midi,
            chord_quality=quality,
            chord_root=self._pitch_class_name(root_midi),
            voicing=direction,
        )

    def _generate_chord_inversion(
        self,
        level: EarTrainingLevel,
    ) -> EarTrainingQuestion:
        """Generate a chord inversion identification question."""

        qualities = (
            "Major",
            "Minor",
            "Diminished",
        )

        inversion_names = (
            "Root Position",
            "First Inversion",
            "Second Inversion",
        )

        root_midi = self.rng.randint(60, 71)
        root_name = self._pitch_class_name(root_midi)
        quality = self.rng.choice(qualities)
        inversion = self.rng.randint(0, 2)
        chord_tones = build_piano_chord_voicing(
            root_midi, quality, inversion
        )

        target_answer = inversion_names[inversion]

        return EarTrainingQuestion(
            level=level,
            exercise_type=ExerciseType.CHORD_INVERSION,
            prompt=(
                "Identify the chord quality and inversion."
                if level == EarTrainingLevel.ACTIVE_RECALL
                else "Identify the chord inversion."
            ),
            target_answer=target_answer,
            midi_notes=chord_tones,
            answer_options=(
                ()
                if level == EarTrainingLevel.ACTIVE_RECALL
                else inversion_names
            ),
            starting_note=root_midi,
            chord_quality=quality,
            chord_root=root_name,
            inversion=inversion,
        )

# ---------------------------------------------------------------------------
# Answer validation
# ---------------------------------------------------------------------------

class EarTrainingAnswerValidator:
    """Validates submitted answers against generated Ear Training questions."""

    INTERVAL_ALIASES = {
        "P1": "perfect unison",
        "m2": "minor second",
        "b2": "minor second",
        "M2": "major second",
        "m3": "minor third",
        "b3": "minor third",
        "M3": "major third",
        "P4": "perfect fourth",
        "A4": "tritone",
        "a4": "tritone",
        "d5": "tritone",
        "TT": "tritone",
        "P5": "perfect fifth",
        "m6": "minor sixth",
        "b6": "minor sixth",
        "M6": "major sixth",
        "m7": "minor seventh",
        "b7": "minor seventh",
        "M7": "major seventh",
        "P8": "perfect octave",
        "maj2": "major second",
        "maj3": "major third",
        "maj6": "major sixth",
        "maj7": "major seventh",
    }

    CHORD_ALIASES = {
        "maj": "major",
        "major triad": "major",
        "min": "minor",
        "minor triad": "minor",
        "dim": "diminished",
        "diminished triad": "diminished",
        "sus": "sus4",
        "suspended fourth": "sus4",
        "suspended second": "sus2",
        "dom7": "dominant 7th",
        "dominant seventh": "dominant 7th",
        "7": "dominant 7th",
        "maj7": "major 7th",
        "major seventh": "major 7th",
        "min7": "minor 7th",
        "minor seventh": "minor 7th",
    }

    NOTE_PATTERN = re.compile(
        r"^([A-Ga-g](?:##|bb|[#bx♯♭♮𝄪𝄫]|)?)(-?\d+)?$"
    )

    @staticmethod
    def _normalize_text(value: str) -> str:
        """Normalize whitespace and capitalization."""

        return " ".join(value.strip().lower().split())

    @classmethod
    def _parse_note_midi(cls, value: str) -> Optional[int]:
        """Convert a written note with octave into its exact MIDI number."""

        match = cls.NOTE_PATTERN.fullmatch(value.strip())

        if match is None or match.group(2) is None:
            return None

        from domain.note_spelling import parse_note

        try:
            spelled_note = parse_note(match.group(1))
            octave = int(match.group(2))
        except (TypeError, ValueError):
            return None

        natural_pitch = {
            "C": 0,
            "D": 2,
            "E": 4,
            "F": 5,
            "G": 7,
            "A": 9,
            "B": 11,
        }

        midi_number = (
            (octave + 1) * 12
            + natural_pitch[spelled_note.letter]
            + spelled_note.accidental
        )

        if not 21 <= midi_number <= 108:
            return None

        return midi_number

    @classmethod
    def _parse_pitch_class(cls, value: str) -> Optional[int]:
        """Convert a written note into a pitch class."""

        from domain.note_spelling import parse_note

        note_name = value.strip()

        # Accept either a pitch-class name or a note with an octave.
        match = cls.NOTE_PATTERN.fullmatch(note_name)

        if match is None:
            return None

        try:
            return parse_note(match.group(1)).pitch_class
        except (TypeError, ValueError):
            return None

    @classmethod
    def _normalize_interval(cls, value: str) -> str:
        """Resolve standard notation and full interval names."""

        # Standard interval notation is case-sensitive.
        notation = value.strip()

        if notation in cls.INTERVAL_ALIASES:
            return cls.INTERVAL_ALIASES[notation]

        # Compound interval notation is case-sensitive.
        for interval in COMPOUND_INTERVAL_CATALOGUE.values():
            if notation in interval.aliases:
                return cls._normalize_text(interval.name)

        # Full names are case-insensitive.
        normalized = cls._normalize_text(value)

        for interval in (
            *INTERVAL_CATALOGUE.values(),
            *COMPOUND_INTERVAL_CATALOGUE.values(),
        ):
            accepted_names = (
                interval.name,
                interval.interval_id.replace("_", " "),
                *interval.aliases,
            )

            if normalized in {
                cls._normalize_text(name)
                for name in accepted_names
            }:
                return cls._normalize_text(interval.name)

        return normalized

    @classmethod
    def _normalize_chord_quality(cls, value: str) -> str:
        """Resolve common chord-quality naming variations."""

        normalized = cls._normalize_text(value)

        return cls.CHORD_ALIASES.get(normalized, normalized)

    @classmethod
    def validate(
        cls,
        question: EarTrainingQuestion,
        submitted_answer: str,
    ) -> bool:
        """Return whether the submitted answer correctly identifies the target."""

        if not isinstance(question, EarTrainingQuestion):
            raise TypeError("question must be an EarTrainingQuestion")

        if not isinstance(submitted_answer, str):
            return False

        answer = submitted_answer.strip()

        if not answer:
            return False

        if question.level == EarTrainingLevel.ACTIVE_RECALL:

            if question.exercise_type == ExerciseType.NOTE_IDENTIFICATION:
                submitted_midi = cls._parse_note_midi(answer)

                return submitted_midi == question.midi_notes[0]

            if question.exercise_type == ExerciseType.INTERVAL_IDENTIFICATION:
                parts = answer.split(" - ", 1)

                if len(parts) != 2:
                    return False

                submitted_note = cls._parse_note_midi(parts[0])
                submitted_interval = cls._normalize_interval(parts[1])

                return (
                    submitted_note == question.starting_note
                    and submitted_interval
                    == cls._normalize_interval(
                        INTERVAL_CATALOGUE[question.interval_id].name
                    )
                )

            if question.exercise_type == ExerciseType.CHORD_ARPEGGIO:
                return (
                    cls._normalize_chord_quality(answer)
                    == cls._normalize_chord_quality(question.target_answer)
                )

            if question.exercise_type == ExerciseType.CHORD_IDENTIFICATION:
                parts = answer.split(" - ", 1)

                if len(parts) != 2:
                    return False

                submitted_root = cls._parse_pitch_class(parts[0])
                submitted_quality = cls._normalize_chord_quality(parts[1])

                target_root = cls._parse_pitch_class(
                    question.chord_root or ""
                )
                target_quality = cls._normalize_chord_quality(
                    question.chord_quality or ""
                )

                return (
                    submitted_root is not None
                    and target_root is not None
                    and submitted_root == target_root
                    and submitted_quality == target_quality
                )

            if question.exercise_type == ExerciseType.CHORD_INVERSION:
                parts = answer.split(" - ", 1)

                if len(parts) != 2:
                    return False

                submitted_quality = cls._normalize_chord_quality(parts[0])

                submitted_inversion = " ".join(
                    parts[1].casefold().replace("-", " ").split()
                )

                inversion_aliases = {
                    "root": "root position",
                    "root position": "root position",
                    "first": "first inversion",
                    "first inversion": "first inversion",
                    "second": "second inversion",
                    "second inversion": "second inversion",
                }

                submitted_inversion = inversion_aliases.get(
                    submitted_inversion,
                    submitted_inversion,
                )

                inversion_names = (
                    "root position",
                    "first inversion",
                    "second inversion",
                )

                if question.inversion is None:
                    return False

                target_inversion = inversion_names[question.inversion]

                return (
                    submitted_quality
                    == cls._normalize_chord_quality(
                        question.chord_quality or ""
                    )
                    and submitted_inversion == target_inversion
                )

            if question.exercise_type == ExerciseType.COMPOUND_INTERVAL:
                submitted_interval = cls._normalize_interval(answer)
                target_interval = cls._normalize_interval(
                    question.target_answer
                )

                return submitted_interval == target_interval

            return False

        if question.exercise_type == ExerciseType.SINGLE_NOTE:
            if question.level == EarTrainingLevel.FOUNDATIONS:
                submitted_pc = cls._parse_pitch_class(answer)
                target_pc = question.midi_notes[0] % 12

                return submitted_pc == target_pc

            submitted_midi = cls._parse_note_midi(answer)

            return submitted_midi == question.midi_notes[0]

        if question.exercise_type == ExerciseType.INTERVAL_IDENTIFICATION:
            parts = answer.split(" - ", 1)

            if len(parts) != 2:
                return False

            submitted_note = cls._parse_note_midi(parts[0])
            submitted_interval = cls._normalize_interval(parts[1])

            return (
                submitted_note == question.starting_note
                and submitted_interval
                == cls._normalize_interval(
                    INTERVAL_CATALOGUE[question.interval_id].name
                )
            )

        if question.exercise_type in (
            ExerciseType.MELODIC_INTERVAL,
            ExerciseType.HARMONIC_INTERVAL,
            ExerciseType.COMPOUND_INTERVAL,
        ):
            submitted_interval = cls._normalize_interval(answer)
            target_interval = cls._normalize_interval(
                question.target_answer
            )

            return submitted_interval == target_interval

        if question.exercise_type == ExerciseType.CHORD_INVERSION:
            submitted = " ".join(
                answer.strip().casefold().replace("-", " ").split()
            )

            aliases = {
                "root": "root position",
                "root position": "root position",
                "first": "first inversion",
                "first inversion": "first inversion",
                "second": "second inversion",
                "second inversion": "second inversion",
            }

            return (
                aliases.get(submitted, submitted)
                == question.target_answer.casefold()
            )

        if question.exercise_type == ExerciseType.CHORD_IDENTIFICATION:
            parts = answer.split(" - ", 1)

            if len(parts) != 2:
                return False

            submitted_root = cls._parse_pitch_class(parts[0])
            submitted_quality = cls._normalize_chord_quality(parts[1])

            if submitted_root is None or question.chord_root is None:
                return False

            target_root = cls._parse_pitch_class(question.chord_root)
            target_quality = cls._normalize_chord_quality(
                question.chord_quality or ""
            )

            return (
                target_root is not None
                and submitted_root == target_root
                and submitted_quality == target_quality
            )

        if question.exercise_type in (ExerciseType.CHORD_QUALITY, ExerciseType.CHORD_ARPEGGIO):
            submitted_quality = cls._normalize_chord_quality(answer)
            target_quality = cls._normalize_chord_quality(
                question.target_answer
            )

            return submitted_quality == target_quality

        return False
