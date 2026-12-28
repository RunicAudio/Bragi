# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Coordinate the lifecycle and captured analysis of vocal exercises."""

from dataclasses import dataclass
from enum import Enum
import math
import threading
import time

import numpy as np

from domain.vocal_training import VocalExerciseType, VocalistLevel, get_curriculum
from dsp.vocal_analysis import VocalPitchAnalysis, VocalPitchAnalyzer


class VocalSessionState(str, Enum):
    """Lifecycle states for a single Vocal Trainer session."""

    IDLE = "idle"
    ACTIVE = "active"
    EXERCISE_COMPLETE = "exercise_complete"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class VocalExercisePlan:
    """Reference material and timing constraints for one vocal exercise."""

    exercise_type: VocalExerciseType
    target_midi_notes: tuple[int, ...]
    target_duration_seconds: float = 1.0
    note_duration_seconds: float | None = None
    gap_seconds: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.exercise_type, VocalExerciseType):
            raise TypeError("exercise_type must be a VocalExerciseType")
        if not self.target_midi_notes:
            raise ValueError("Target MIDI notes must contain at least one note.")
        if any(
            isinstance(note, bool) or not isinstance(note, int) or not 0 <= note <= 127
            for note in self.target_midi_notes
        ):
            raise ValueError("Target MIDI notes must be integers from 0 to 127.")
        if (
            isinstance(self.target_duration_seconds, bool)
            or not isinstance(self.target_duration_seconds, (int, float))
            or not math.isfinite(self.target_duration_seconds)
            or self.target_duration_seconds <= 0
        ):
            raise ValueError("Target duration must be a finite positive number.")
        if self.note_duration_seconds is not None and (
            isinstance(self.note_duration_seconds, bool)
            or not isinstance(self.note_duration_seconds, (int, float))
            or not math.isfinite(self.note_duration_seconds)
            or self.note_duration_seconds <= 0
        ):
            raise ValueError("Note duration must be a finite positive number.")
        if (
            isinstance(self.gap_seconds, bool)
            or not isinstance(self.gap_seconds, (int, float))
            or not math.isfinite(self.gap_seconds)
            or self.gap_seconds < 0
        ):
            raise ValueError("Gap duration must be a finite non-negative number.")
        if self.exercise_type == VocalExerciseType.SCALE_SINGING:
            if self.note_duration_seconds is None:
                raise ValueError("Scale exercises require note timing information.")
        elif self.note_duration_seconds is not None or self.gap_seconds != 0:
            raise ValueError("Per-note timing is only valid for scale exercises.")


@dataclass(frozen=True)
class VocalExerciseAttempt:
    """Immutable record of the analysis captured during one exercise attempt."""

    level: VocalistLevel
    exercise_type: VocalExerciseType
    target_midi_notes: tuple[int, ...]
    target_duration_seconds: float
    started_at: float
    completed_at: float
    analyses: tuple[VocalPitchAnalysis, ...]
    analysis_timestamps: tuple[float, ...]
    note_duration_seconds: float | None = None
    gap_seconds: float = 0.0

    @property
    def elapsed_seconds(self) -> float:
        """Return the wall-clock duration of this attempt."""
        return max(0.0, self.completed_at - self.started_at)

    @property
    def voiced_frame_count(self) -> int:
        """Return the number of captured frames classified as voiced."""
        return sum(result.is_voiced for result in self.analyses)


class VocalTrainingSession:
    """Manage exercise state and route PCM frames through a vocal analyzer.

    The session does not own microphone capture or decide academic progression.
    Callers supply PCM frames from the shared AudioEngine and explicitly finish
    or cancel each attempt.
    """

    def __init__(
        self,
        level: VocalistLevel = VocalistLevel.FRESHMAN,
        unlocked_level: VocalistLevel = VocalistLevel.FRESHMAN,
        analyzer: VocalPitchAnalyzer | None = None,
    ) -> None:
        if not isinstance(level, VocalistLevel):
            raise TypeError("level must be a VocalistLevel")
        if not isinstance(unlocked_level, VocalistLevel):
            raise TypeError("unlocked_level must be a VocalistLevel")
        if level > unlocked_level:
            raise ValueError("Cannot start a session for a level that is still locked.")
        if analyzer is not None and not isinstance(analyzer, VocalPitchAnalyzer):
            raise TypeError("analyzer must be a VocalPitchAnalyzer or None")

        self.level = level
        self.unlocked_level = unlocked_level
        self.analyzer = analyzer or VocalPitchAnalyzer()
        self.state = VocalSessionState.IDLE
        self.active_plan: VocalExercisePlan | None = None
        self._started_at: float | None = None
        self._last_timestamp: float | None = None
        self._analyses: list[VocalPitchAnalysis] = []
        self._analysis_timestamps: list[float] = []
        self._lock = threading.RLock()

    def begin_exercise(
        self,
        plan: VocalExercisePlan,
        started_at: float | None = None,
    ) -> None:
        """Start a required exercise and clear temporal analysis history."""
        if not isinstance(plan, VocalExercisePlan):
            raise TypeError("plan must be a VocalExercisePlan")
        required = get_curriculum(self.level).required_exercises
        if plan.exercise_type not in required:
            raise ValueError("Exercise is not part of the selected level's curriculum.")

        now = time.monotonic() if started_at is None else float(started_at)
        if not math.isfinite(now):
            raise ValueError("started_at must be finite.")

        with self._lock:
            if self.state == VocalSessionState.ACTIVE:
                raise RuntimeError("An exercise is already active.")
            self.analyzer.reset()
            self.active_plan = plan
            self._started_at = now
            self._last_timestamp = now
            self._analyses = []
            self._analysis_timestamps = []
            self.state = VocalSessionState.ACTIVE

    def record_analysis(
        self,
        result: VocalPitchAnalysis,
        timestamp: float | None = None,
    ) -> None:
        """Record a result delivered by the shared AudioEngine analyzer.

        This path avoids running a second vocal analyzer for the same captured
        audio. The timestamp must use the same monotonic clock as the session.
        """
        if not isinstance(result, VocalPitchAnalysis):
            raise TypeError("result must be a VocalPitchAnalysis")
        with self._lock:
            if self.state != VocalSessionState.ACTIVE:
                raise RuntimeError("No active vocal exercise.")
            now = time.monotonic() if timestamp is None else float(timestamp)
            if not math.isfinite(now):
                raise ValueError("timestamp must be finite.")
            if self._last_timestamp is not None and now < self._last_timestamp:
                raise ValueError("Frame timestamps must not move backwards.")
            self._analyses.append(result)
            self._analysis_timestamps.append(now)
            self._last_timestamp = now

    def process_frame(
        self,
        pcm_frame: np.ndarray,
        timestamp: float | None = None,
    ) -> VocalPitchAnalysis:
        """Analyze one PCM frame while an exercise is active."""
        with self._lock:
            if self.state != VocalSessionState.ACTIVE:
                raise RuntimeError("No active vocal exercise.")
            now = time.monotonic() if timestamp is None else float(timestamp)
            if not math.isfinite(now):
                raise ValueError("timestamp must be finite.")
            if self._last_timestamp is not None and now < self._last_timestamp:
                raise ValueError("Frame timestamps must not move backwards.")
            result = self.analyzer.analyze_frame(pcm_frame, timestamp=now)
            self._analyses.append(result)
            self._analysis_timestamps.append(now)
            self._last_timestamp = now
            return result

    def finish_exercise(
        self, completed_at: float | None = None
    ) -> VocalExerciseAttempt:
        """Finish the active attempt and return its immutable analysis record."""
        with self._lock:
            if self.state != VocalSessionState.ACTIVE or self.active_plan is None:
                raise RuntimeError("No active vocal exercise.")
            now = time.monotonic() if completed_at is None else float(completed_at)
            if not math.isfinite(now):
                raise ValueError("completed_at must be finite.")
            if self._last_timestamp is not None and now < self._last_timestamp:
                raise ValueError("Completion time cannot precede the last frame.")

            attempt = VocalExerciseAttempt(
                level=self.level,
                exercise_type=self.active_plan.exercise_type,
                target_midi_notes=self.active_plan.target_midi_notes,
                target_duration_seconds=self.active_plan.target_duration_seconds,
                started_at=self._started_at if self._started_at is not None else now,
                completed_at=now,
                analyses=tuple(self._analyses),
                analysis_timestamps=tuple(self._analysis_timestamps),
                note_duration_seconds=self.active_plan.note_duration_seconds,
                gap_seconds=self.active_plan.gap_seconds,
            )
            self.state = VocalSessionState.EXERCISE_COMPLETE
            self._last_timestamp = now
            return attempt

    def cancel_exercise(self) -> None:
        """Discard the active attempt without creating a result."""
        with self._lock:
            if self.state != VocalSessionState.ACTIVE:
                raise RuntimeError("No active vocal exercise.")
            self.analyzer.reset()
            self.active_plan = None
            self._started_at = None
            self._last_timestamp = None
            self._analyses = []
            self._analysis_timestamps = []
            self.state = VocalSessionState.CANCELLED

    def reset(self) -> None:
        """Return the session to idle so another attempt can be started."""
        with self._lock:
            if self.state == VocalSessionState.ACTIVE:
                raise RuntimeError("Finish or cancel the active exercise before reset.")
            self.analyzer.reset()
            self.active_plan = None
            self._started_at = None
            self._last_timestamp = None
            self._analyses = []
            self._analysis_timestamps = []
            self.state = VocalSessionState.IDLE
