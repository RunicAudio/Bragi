# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Generate range-aware reference material for the complete vocal curriculum."""

from dataclasses import dataclass
from enum import Enum
import math
import random
from typing import TYPE_CHECKING

from domain.music_theory import PIANO_MAX_MIDI, PIANO_MIN_MIDI
from domain.vocal_training import VocalExerciseType

if TYPE_CHECKING:
    from domain.vocal_session import VocalExercisePlan


class VocalScaleType(str, Enum):
    """Basic scale patterns supported by Freshman vocal exercises."""

    MAJOR = "major"
    NATURAL_MINOR = "natural_minor"


class VocalScaleLength(str, Enum):
    """Difficulty/size of a beginner scale exercise."""

    FIVE_NOTE = "five_note"
    FULL_OCTAVE = "full_octave"


class VocalScaleDirection(str, Enum):
    """Playback and singing direction for a scale exercise."""

    ASCENDING = "ascending"
    DESCENDING = "descending"


class VocalRangePreset(str, Enum):
    """Starting vocal-range presets; individual comfortable ranges vary."""

    MALE = "male"
    FEMALE = "female"


@dataclass(frozen=True)
class VocalRange:
    """Configurable playable MIDI range; this is not a voice-type classification."""

    minimum_midi: int = 48
    maximum_midi: int = 84

    def __post_init__(self) -> None:
        if (
            isinstance(self.minimum_midi, bool)
            or not isinstance(self.minimum_midi, int)
            or isinstance(self.maximum_midi, bool)
            or not isinstance(self.maximum_midi, int)
        ):
            raise TypeError("Vocal range limits must be integer MIDI notes.")
        if (
            not PIANO_MIN_MIDI
            <= self.minimum_midi
            <= self.maximum_midi
            <= PIANO_MAX_MIDI
        ):
            raise ValueError(
                f"Vocal range must be within MIDI {PIANO_MIN_MIDI} and {PIANO_MAX_MIDI}."
            )


def vocal_range_for_preset(preset: VocalRangePreset) -> VocalRange:
    """Return a conservative beginner practice range for a voice preset."""
    if preset == VocalRangePreset.MALE:
        return VocalRange(minimum_midi=48, maximum_midi=67)  # C3–G4
    if preset == VocalRangePreset.FEMALE:
        return VocalRange(minimum_midi=55, maximum_midi=74)  # G3–D5
    raise TypeError("preset must be a VocalRangePreset.")


@dataclass(frozen=True)
class VocalReference:
    """Generated target pitches and playback timing for one vocal exercise."""

    exercise_type: VocalExerciseType
    target_midi_notes: tuple[int, ...]
    target_duration_seconds: float
    note_duration_seconds: float
    gap_seconds: float = 0.15
    scale_type: VocalScaleType | None = None
    scale_length: VocalScaleLength | None = None
    scale_direction: VocalScaleDirection | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.exercise_type, VocalExerciseType):
            raise TypeError("exercise_type must be a VocalExerciseType.")
        if not self.target_midi_notes:
            raise ValueError("A vocal reference must contain at least one target note.")
        if any(
            isinstance(note, bool)
            or not isinstance(note, int)
            or not PIANO_MIN_MIDI <= note <= PIANO_MAX_MIDI
            for note in self.target_midi_notes
        ):
            raise ValueError("Target notes must be supported integer MIDI notes.")
        for value, name in (
            (self.target_duration_seconds, "target duration"),
            (self.note_duration_seconds, "note duration"),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"{name} must be a finite positive number.")
        if (
            isinstance(self.gap_seconds, bool)
            or not isinstance(self.gap_seconds, (int, float))
            or not math.isfinite(self.gap_seconds)
            or self.gap_seconds < 0
        ):
            raise ValueError("Gap duration must be a finite non-negative number.")
        if (
            self.exercise_type == VocalExerciseType.TWO_PITCH_MATCHING
            and len(self.target_midi_notes) != 2
        ):
            raise ValueError(
                "Two-pitch matching references require exactly two target notes."
            )
        if self.exercise_type == VocalExerciseType.SCALE_SINGING:
            if not isinstance(self.scale_type, VocalScaleType):
                raise TypeError("Scale references require a VocalScaleType.")
            if not isinstance(self.scale_length, VocalScaleLength):
                raise TypeError("Scale references require a VocalScaleLength.")
            if not isinstance(self.scale_direction, VocalScaleDirection):
                raise TypeError("Scale references require a VocalScaleDirection.")
            expected_count = 5 if self.scale_length == VocalScaleLength.FIVE_NOTE else 8
            if len(self.target_midi_notes) != expected_count:
                raise ValueError(
                    f"{self.scale_length.value} scale references require "
                    f"exactly {expected_count} target notes."
                )
        elif any(
            value is not None
            for value in (self.scale_type, self.scale_length, self.scale_direction)
        ):
            raise ValueError("Only scale references can specify scale settings.")
        if (
            self.exercise_type
            in (VocalExerciseType.PITCH_MATCHING, VocalExerciseType.SUSTAINED_NOTE)
            and len(self.target_midi_notes) != 1
        ):
            raise ValueError("Single-note references require exactly one target note.")

    def to_session_plan(self) -> "VocalExercisePlan":
        """Convert generated targets and timing into a session plan."""
        from domain.vocal_session import VocalExercisePlan

        return VocalExercisePlan(
            exercise_type=self.exercise_type,
            target_midi_notes=self.target_midi_notes,
            target_duration_seconds=self.target_duration_seconds,
            note_duration_seconds=(
                self.note_duration_seconds if len(self.target_midi_notes) > 1 else None
            ),
            gap_seconds=(self.gap_seconds if len(self.target_midi_notes) > 1 else 0.0),
        )


class VocalReferenceGenerator:
    """Create reproducible, range-aware targets without owning audio playback."""

    _SCALE_INTERVALS = {
        VocalScaleType.MAJOR: {
            VocalScaleLength.FIVE_NOTE: (0, 2, 4, 5, 7),
            VocalScaleLength.FULL_OCTAVE: (0, 2, 4, 5, 7, 9, 11, 12),
        },
        VocalScaleType.NATURAL_MINOR: {
            VocalScaleLength.FIVE_NOTE: (0, 2, 3, 5, 7),
            VocalScaleLength.FULL_OCTAVE: (0, 2, 3, 5, 7, 8, 10, 12),
        },
    }

    def __init__(
        self,
        vocal_range: VocalRange | None = None,
        rng: random.Random | None = None,
    ) -> None:
        if vocal_range is not None and not isinstance(vocal_range, VocalRange):
            raise TypeError("vocal_range must be a VocalRange or None.")
        if rng is not None and not isinstance(rng, random.Random):
            raise TypeError("rng must be a random.Random instance or None.")
        self.vocal_range = vocal_range or VocalRange()
        self._rng = rng or random.Random()

    def generate(
        self,
        exercise_type: VocalExerciseType,
        root_midi: int | None = None,
        scale_type: VocalScaleType | None = None,
        scale_length: VocalScaleLength | None = None,
        scale_direction: VocalScaleDirection | None = None,
        target_duration_seconds: float | None = None,
    ) -> VocalReference:
        """Generate an exercise-specific pitch pattern inside the singer's range."""
        if not isinstance(exercise_type, VocalExerciseType):
            raise TypeError("exercise_type must be a VocalExerciseType.")
        if exercise_type == VocalExerciseType.SCALE_SINGING:
            selected_scale = scale_type or VocalScaleType.MAJOR
            selected_length = scale_length or VocalScaleLength.FIVE_NOTE
            selected_direction = scale_direction or VocalScaleDirection.ASCENDING
            if not isinstance(selected_scale, VocalScaleType):
                raise TypeError("scale_type must be a VocalScaleType.")
            if not isinstance(selected_length, VocalScaleLength):
                raise TypeError("scale_length must be a VocalScaleLength.")
            if not isinstance(selected_direction, VocalScaleDirection):
                raise TypeError("scale_direction must be a VocalScaleDirection.")
            intervals = self._SCALE_INTERVALS[selected_scale][selected_length]
            span = intervals[-1]
            if selected_direction == VocalScaleDirection.ASCENDING:
                root_limit = self.vocal_range.maximum_midi - span
                if root_limit < self.vocal_range.minimum_midi:
                    raise ValueError(
                        "Vocal range is too narrow for the selected scale."
                    )
                root = self._select_root(root_midi, root_limit)
                notes = tuple(root + interval for interval in intervals)
            else:
                root_minimum = self.vocal_range.minimum_midi + span
                if root_minimum > self.vocal_range.maximum_midi:
                    raise ValueError(
                        "Vocal range is too narrow for the selected scale."
                    )
                if root_midi is None:
                    root = self._rng.randint(
                        root_minimum, self.vocal_range.maximum_midi
                    )
                else:
                    if isinstance(root_midi, bool) or not isinstance(root_midi, int):
                        raise TypeError("root_midi must be an integer MIDI note.")
                    if not root_minimum <= root_midi <= self.vocal_range.maximum_midi:
                        raise ValueError(
                            "Root note is outside the configured vocal range "
                            "for the selected scale direction."
                        )
                    root = root_midi
                notes = tuple(root - interval for interval in intervals)
            note_duration, gap_duration = 0.55, 0.12
        else:
            if any(
                value is not None
                for value in (scale_type, scale_length, scale_direction)
            ):
                raise ValueError("Scale settings are only valid for scale singing.")
            selected_scale = None
            root = self._select_root(root_midi, self.vocal_range.maximum_midi)
            notes, note_duration, gap_duration = self._exercise_pattern(
                exercise_type, root
            )
        if exercise_type == VocalExerciseType.PITCH_MATCHING:
            default_duration = 1.5
        elif exercise_type == VocalExerciseType.SUSTAINED_NOTE:
            default_duration = 2.0
        else:
            default_duration = (
                len(notes) * note_duration + (len(notes) - 1) * gap_duration
            )
        duration = (
            default_duration
            if target_duration_seconds is None
            else target_duration_seconds
        )
        return VocalReference(
            exercise_type=exercise_type,
            target_midi_notes=notes,
            target_duration_seconds=duration,
            note_duration_seconds=note_duration,
            gap_seconds=gap_duration,
            scale_type=selected_scale,
            scale_length=(
                selected_length
                if exercise_type == VocalExerciseType.SCALE_SINGING
                else None
            ),
            scale_direction=(
                selected_direction
                if exercise_type == VocalExerciseType.SCALE_SINGING
                else None
            ),
        )

    def _exercise_pattern(
        self, exercise_type: VocalExerciseType, root: int
    ) -> tuple[tuple[int, ...], float, float]:
        """Build a musically meaningful note pattern for one exercise category."""
        low, high = self.vocal_range.minimum_midi, self.vocal_range.maximum_midi

        def fit(intervals: tuple[int, ...]) -> tuple[int, ...]:
            if root + max(intervals) <= high:
                return tuple(root + interval for interval in intervals)
            if root - max(intervals) >= low:
                return tuple(root - interval for interval in intervals)
            raise ValueError("Configured vocal range is too narrow for this exercise.")

        if exercise_type == VocalExerciseType.PITCH_MATCHING:
            return (root,), 0.9, 0.0
        if exercise_type == VocalExerciseType.TWO_PITCH_MATCHING:
            semitones = self._rng.choice((2, 3, 4, 5))
            valid_directions = tuple(
                direction
                for direction in (-1, 1)
                if low <= root + direction * semitones <= high
            )
            if not valid_directions:
                raise ValueError(
                    "Configured vocal range is too narrow for two-pitch matching."
                )
            direction = self._rng.choice(valid_directions)
            return (root, root + direction * semitones), 1.0, 0.35
        if exercise_type == VocalExerciseType.SUSTAINED_NOTE:
            return (root,), 1.2, 0.0
        if exercise_type == VocalExerciseType.INTERVAL_SINGING:
            semitones = self._rng.choice((2, 3, 4, 5, 7, 8, 9, 12))
            valid_directions = tuple(
                direction
                for direction in (-1, 1)
                if low <= root + direction * semitones <= high
            )
            if not valid_directions:
                raise ValueError(
                    "Configured vocal range is too narrow for the selected interval."
                )
            direction = self._rng.choice(valid_directions)
            return (root, root + direction * semitones), 0.85, 0.25
        if exercise_type in (
            VocalExerciseType.ARPEGGIO_SINGING,
            VocalExerciseType.EXTENDED_ARPEGGIOS,
        ):
            intervals = (
                (0, 4, 7, 12, 7, 4, 0)
                if exercise_type == VocalExerciseType.ARPEGGIO_SINGING
                else (0, 4, 7, 10, 14, 12, 10, 7, 4, 0)
            )
            return fit(intervals), 0.65, 0.12
        if exercise_type == VocalExerciseType.PITCH_SLIDES:
            return fit((0, 7, 0)), 1.0, 0.0
        if exercise_type == VocalExerciseType.CHROMATIC_SCALES:
            return fit(tuple(range(13))), 0.42, 0.08
        if exercise_type == VocalExerciseType.MELODIC_REPRODUCTION:
            intervals = self._rng.choice(
                ((0, 2, 4, 2, 0), (0, 3, 5, 4, 2, 0), (0, 5, 3, 7, 5, 0))
            )
            return fit(intervals), 0.65, 0.15
        if exercise_type == VocalExerciseType.VIBRATO_CONTROL:
            return (root,), 5.0, 0.0
        if exercise_type == VocalExerciseType.REGISTER_TRANSITIONS:
            span = min(12, high - low)
            if span < 7:
                raise ValueError(
                    "Configured vocal range is too narrow for register transitions."
                )
            start = min(max(root, low), high - span)
            return (start, start + span, start + span - 2, start + span), 1.1, 0.2
        if exercise_type == VocalExerciseType.ADVANCED_MELODIC_REPRODUCTION:
            intervals = self._rng.choice(
                ((0, 4, 2, 7, 5, 9, 7, 4, 0), (0, 3, 7, 5, 2, 6, 4, 0))
            )
            return fit(intervals), 0.58, 0.12
        if exercise_type == VocalExerciseType.EXPRESSIVE_PITCH_CONTROL:
            return fit((0, 2, 5, 7, 5, 2, 0)), 0.9, 0.1
        raise ValueError(f"No reference pattern is defined for {exercise_type.value}.")

    def _select_root(self, root_midi: int | None, maximum_root: int) -> int:
        if root_midi is None:
            return self._rng.randint(self.vocal_range.minimum_midi, maximum_root)
        if isinstance(root_midi, bool) or not isinstance(root_midi, int):
            raise TypeError("root_midi must be an integer MIDI note.")
        if not self.vocal_range.minimum_midi <= root_midi <= maximum_root:
            raise ValueError("Root note is outside the configured vocal range.")
        return root_midi
