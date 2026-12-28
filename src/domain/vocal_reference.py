# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Generate configurable reference material for introductory vocal exercises."""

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


@dataclass(frozen=True)
class VocalReference:
    """Generated target pitches and playback timing for one vocal exercise."""

    exercise_type: VocalExerciseType
    target_midi_notes: tuple[int, ...]
    target_duration_seconds: float
    note_duration_seconds: float
    gap_seconds: float = 0.15
    scale_type: VocalScaleType | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.exercise_type, VocalExerciseType):
            raise TypeError("exercise_type must be a VocalExerciseType.")
        if self.exercise_type not in (
            VocalExerciseType.PITCH_MATCHING,
            VocalExerciseType.SUSTAINED_NOTE,
            VocalExerciseType.SCALE_SINGING,
        ):
            raise ValueError(
                "Reference generation is not implemented for this exercise."
            )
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
        if self.exercise_type == VocalExerciseType.SCALE_SINGING:
            if not isinstance(self.scale_type, VocalScaleType):
                raise TypeError("Scale references require a VocalScaleType.")
            if len(self.target_midi_notes) != 15:
                raise ValueError(
                    "A basic scale reference must contain 15 target notes."
                )
        elif self.scale_type is not None:
            raise ValueError("Only scale references can specify a scale type.")

    def to_session_plan(self) -> "VocalExercisePlan":
        """Convert generated targets and timing into a session plan."""
        from domain.vocal_session import VocalExercisePlan

        return VocalExercisePlan(
            exercise_type=self.exercise_type,
            target_midi_notes=self.target_midi_notes,
            target_duration_seconds=self.target_duration_seconds,
            note_duration_seconds=(
                self.note_duration_seconds
                if self.exercise_type == VocalExerciseType.SCALE_SINGING
                else None
            ),
            gap_seconds=(
                self.gap_seconds
                if self.exercise_type == VocalExerciseType.SCALE_SINGING
                else 0.0
            ),
        )


class VocalReferenceGenerator:
    """Create reproducible, range-aware targets without owning audio playback."""

    _SCALE_INTERVALS = {
        VocalScaleType.MAJOR: (0, 2, 4, 5, 7, 9, 11, 12, 11, 9, 7, 5, 4, 2, 0),
        VocalScaleType.NATURAL_MINOR: (
            0,
            2,
            3,
            5,
            7,
            8,
            10,
            12,
            10,
            8,
            7,
            5,
            3,
            2,
            0,
        ),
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
        target_duration_seconds: float | None = None,
    ) -> VocalReference:
        """Generate a target for pitch matching, sustained note, or basic scale."""
        if not isinstance(exercise_type, VocalExerciseType):
            raise TypeError("exercise_type must be a VocalExerciseType.")
        supported = (
            VocalExerciseType.PITCH_MATCHING,
            VocalExerciseType.SUSTAINED_NOTE,
            VocalExerciseType.SCALE_SINGING,
        )
        if exercise_type not in supported:
            raise ValueError(
                "Reference generation is not implemented for this exercise."
            )

        selected_scale = None
        if exercise_type == VocalExerciseType.SCALE_SINGING:
            selected_scale = scale_type or VocalScaleType.MAJOR
            if not isinstance(selected_scale, VocalScaleType):
                raise TypeError("scale_type must be a VocalScaleType.")
            highest_root = self.vocal_range.maximum_midi - 12
            if highest_root < self.vocal_range.minimum_midi:
                raise ValueError(
                    "Vocal range must span at least one octave for scales."
                )
            root = self._select_root(root_midi, highest_root)
            notes = tuple(
                root + interval for interval in self._SCALE_INTERVALS[selected_scale]
            )
            note_duration = 0.55
            gap_duration = 0.12
            default_target_duration = (
                len(notes) * note_duration + (len(notes) - 1) * gap_duration
            )
        else:
            if scale_type is not None:
                raise ValueError("scale_type is only valid for scale singing.")
            root = self._select_root(root_midi, self.vocal_range.maximum_midi)
            notes = (root,)
            gap_duration = 0.0
            if exercise_type == VocalExerciseType.SUSTAINED_NOTE:
                note_duration = 1.2
                default_target_duration = 4.0
            else:
                note_duration = 0.9
                default_target_duration = 1.5

        duration = (
            default_target_duration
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
        )

    def _select_root(self, root_midi: int | None, maximum_root: int) -> int:
        if root_midi is None:
            return self._rng.randint(self.vocal_range.minimum_midi, maximum_root)
        if isinstance(root_midi, bool) or not isinstance(root_midi, int):
            raise TypeError("root_midi must be an integer MIDI note.")
        if not self.vocal_range.minimum_midi <= root_midi <= maximum_root:
            raise ValueError("Root note is outside the configured vocal range.")
        return root_midi
