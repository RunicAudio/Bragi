# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Coordinate Vocal Trainer references, shared audio capture, and scoring."""

from collections.abc import Callable
from enum import Enum
import logging
import threading

from core.vocal_reference_player import VocalReferencePlayer
from domain.vocal_progression import (
    VocalAssessmentResult,
    evaluate_vocal_assessment,
)
from domain.vocal_reference import (
    VocalReference,
    VocalReferenceGenerator,
    VocalScaleType,
)
from domain.vocal_scoring import VocalExerciseScore, score_vocal_attempt
from domain.vocal_session import VocalExerciseAttempt, VocalTrainingSession
from domain.vocal_training import (
    VocalExerciseType,
    VocalistLevel,
    get_curriculum,
)
from dsp.audio_engine import AudioEngine
from dsp.vocal_analysis import VocalPitchAnalysis

logger = logging.getLogger("bragi.vocal")


class VocalExerciseState(str, Enum):
    """States for one guided vocal exercise workflow."""

    IDLE = "idle"
    PLAYING_REFERENCE = "playing_reference"
    RECORDING = "recording"
    SCORED = "scored"
    CANCELLED = "cancelled"


class VocalExerciseController:
    """Connect the existing audio engine and synth to the vocal domain layer.

    Reference playback completes before capture begins. Captured analysis is
    delivered by AudioEngine's existing DSP worker; this controller never
    creates a microphone stream or runs a second pitch analyzer.
    """

    def __init__(
        self,
        audio_engine: AudioEngine | None = None,
        reference_generator: VocalReferenceGenerator | None = None,
        reference_player: VocalReferencePlayer | None = None,
        level: VocalistLevel = VocalistLevel.FRESHMAN,
        unlocked_level: VocalistLevel = VocalistLevel.FRESHMAN,
        on_state_change: Callable[[VocalExerciseState], None] | None = None,
    ) -> None:
        if not isinstance(level, VocalistLevel):
            raise TypeError("level must be a VocalistLevel.")
        if not isinstance(unlocked_level, VocalistLevel):
            raise TypeError("unlocked_level must be a VocalistLevel.")
        if level > unlocked_level:
            raise ValueError("Cannot open a vocalist level that is still locked.")
        if on_state_change is not None and not callable(on_state_change):
            raise TypeError("on_state_change must be callable or None.")

        self.audio_engine = audio_engine or AudioEngine.get_instance()
        self.reference_generator = reference_generator or VocalReferenceGenerator()
        self.reference_player = reference_player or VocalReferencePlayer()
        self.level = level
        self.unlocked_level = unlocked_level
        self.session = VocalTrainingSession(
            level=level,
            unlocked_level=unlocked_level,
        )
        self.on_state_change = on_state_change

        self.state = VocalExerciseState.IDLE
        self.active_reference: VocalReference | None = None
        self.last_attempt: VocalExerciseAttempt | None = None
        self.last_score: VocalExerciseScore | None = None
        self.exercise_scores: dict[VocalExerciseType, float] = {}
        self._lock = threading.RLock()
        self._generation = 0

    def start_exercise(
        self,
        exercise_type: VocalExerciseType,
        root_midi: int | None = None,
        scale_type: VocalScaleType | None = None,
    ) -> VocalReference:
        """Generate and play a required exercise reference."""
        if not isinstance(exercise_type, VocalExerciseType):
            raise TypeError("exercise_type must be a VocalExerciseType.")
        if exercise_type not in get_curriculum(self.level).required_exercises:
            raise ValueError("Exercise is not part of the selected level's curriculum.")

        with self._lock:
            if self.state in (
                VocalExerciseState.PLAYING_REFERENCE,
                VocalExerciseState.RECORDING,
            ):
                raise RuntimeError("An exercise is already in progress.")

            reference = self.reference_generator.generate(
                exercise_type,
                root_midi=root_midi,
                scale_type=scale_type,
            )
            self._generation += 1
            generation = self._generation
            self.active_reference = reference
            self.last_attempt = None
            self.last_score = None
            self.state = VocalExerciseState.PLAYING_REFERENCE

        self._notify_state_change(VocalExerciseState.PLAYING_REFERENCE)
        try:
            self.reference_player.play(
                reference,
                on_complete=lambda: self._on_reference_complete(generation),
            )
        except Exception:
            with self._lock:
                if generation == self._generation:
                    self.state = VocalExerciseState.IDLE
                    self.active_reference = None
            self._notify_state_change(VocalExerciseState.IDLE)
            raise
        return reference

    def _on_reference_complete(self, generation: int) -> None:
        """Begin recording after the reference has finished playing."""
        with self._lock:
            if (
                generation != self._generation
                or self.state != VocalExerciseState.PLAYING_REFERENCE
                or self.active_reference is None
            ):
                return

            try:
                self.session.begin_exercise(self.active_reference.to_session_plan())
                self.audio_engine.set_vocal_analysis_listener(self._record_analysis)
            except Exception:
                logger.exception("Could not start the Vocal Trainer capture session.")
                self.state = VocalExerciseState.IDLE
                self.active_reference = None
                state = VocalExerciseState.IDLE
            else:
                self.state = VocalExerciseState.RECORDING
                state = VocalExerciseState.RECORDING

        self._notify_state_change(state)

    def _record_analysis(self, result: VocalPitchAnalysis) -> None:
        """Store already-computed analysis from the shared AudioEngine worker."""
        with self._lock:
            if self.state != VocalExerciseState.RECORDING:
                return
            try:
                self.session.record_analysis(result)
            except (RuntimeError, TypeError, ValueError):
                logger.exception("Could not record a vocal analysis frame.")

    def finish_exercise(self) -> VocalExerciseScore:
        """Stop capture, score the attempt, and retain its exercise result."""
        with self._lock:
            if (
                self.state != VocalExerciseState.RECORDING
                or self.active_reference is None
            ):
                raise RuntimeError("No vocal exercise is currently recording.")

            self.audio_engine.set_vocal_analysis_listener(None)
            attempt = self.session.finish_exercise()
            score = score_vocal_attempt(attempt, self.active_reference)
            self.last_attempt = attempt
            self.last_score = score
            self.exercise_scores[score.exercise_type] = score.overall_score
            self.state = VocalExerciseState.SCORED

        self._notify_state_change(VocalExerciseState.SCORED)
        return score

    def cancel_exercise(self) -> None:
        """Cancel playback or recording without replacing a previous score."""
        with self._lock:
            if self.state not in (
                VocalExerciseState.PLAYING_REFERENCE,
                VocalExerciseState.RECORDING,
            ):
                raise RuntimeError("No vocal exercise is currently in progress.")

            self._generation += 1
            if self.state == VocalExerciseState.RECORDING:
                self.audio_engine.set_vocal_analysis_listener(None)
                self.session.cancel_exercise()
            self.active_reference = None
            self.state = VocalExerciseState.CANCELLED

        self._notify_state_change(VocalExerciseState.CANCELLED)

    def assess_level(self) -> VocalAssessmentResult:
        """Evaluate the completed required exercises and update the unlock."""
        with self._lock:
            if self.state in (
                VocalExerciseState.PLAYING_REFERENCE,
                VocalExerciseState.RECORDING,
            ):
                raise RuntimeError("Finish or cancel the active exercise first.")

            result = evaluate_vocal_assessment(
                self.level,
                self.exercise_scores,
                unlocked_level=self.unlocked_level,
            )
            self.unlocked_level = result.unlocked_level
            self.session.unlocked_level = result.unlocked_level
            return result

    def _notify_state_change(self, state: VocalExerciseState) -> None:
        """Notify the presentation layer without holding the controller lock."""
        if self.on_state_change is not None:
            try:
                self.on_state_change(state)
            except Exception:
                logger.exception("Vocal Trainer state callback failed.")
