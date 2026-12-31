# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Coordinate Vocal Trainer references, shared audio capture, and scoring."""

from collections.abc import Callable, Mapping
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
    VocalScaleDirection,
    VocalScaleLength,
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
from domain.vocal_analysis_data import VocalPitchAnalysis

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
        on_analysis: Callable[[VocalPitchAnalysis], None] | None = None,
        callback_dispatcher: Callable[[Callable[[], None]], None] | None = None,
    ) -> None:
        if not isinstance(level, VocalistLevel):
            raise TypeError("level must be a VocalistLevel.")
        if not isinstance(unlocked_level, VocalistLevel):
            raise TypeError("unlocked_level must be a VocalistLevel.")
        if level > unlocked_level:
            raise ValueError("Cannot open a vocalist level that is still locked.")
        if on_state_change is not None and not callable(on_state_change):
            raise TypeError("on_state_change must be callable or None.")
        if on_analysis is not None and not callable(on_analysis):
            raise TypeError("on_analysis must be callable or None.")
        if callback_dispatcher is not None and not callable(callback_dispatcher):
            raise TypeError("callback_dispatcher must be callable or None.")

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
        self.on_analysis = on_analysis
        self.callback_dispatcher = callback_dispatcher

        self.state = VocalExerciseState.IDLE
        self.active_reference: VocalReference | None = None
        self.last_attempt: VocalExerciseAttempt | None = None
        self.last_score: VocalExerciseScore | None = None
        self.exercise_scores: dict[tuple[VocalistLevel, VocalExerciseType], float] = {}
        self.last_error: str | None = None
        self._playback_handle = None
        self._lock = threading.RLock()
        self._generation = 0

    def start_exercise(
        self,
        exercise_type: VocalExerciseType,
        root_midi: int | None = None,
        scale_type: VocalScaleType | None = None,
        scale_length: VocalScaleLength | None = None,
        scale_direction: VocalScaleDirection | None = None,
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
                scale_length=scale_length,
                scale_direction=scale_direction,
            )
            self._generation += 1
            generation = self._generation
            self.active_reference = reference
            self.last_attempt = None
            self.last_score = None
            self.last_error = None
            self.state = VocalExerciseState.PLAYING_REFERENCE

        self._notify_state_change(VocalExerciseState.PLAYING_REFERENCE)
        try:
            playback_handle = self.reference_player.play(
                reference,
                on_complete=lambda: self._on_reference_complete(generation),
                on_error=lambda error: self._on_reference_error(generation, error),
            )
            with self._lock:
                if (
                    generation == self._generation
                    and self.state == VocalExerciseState.PLAYING_REFERENCE
                ):
                    self._playback_handle = playback_handle
                elif playback_handle is not None:
                    self.reference_player.cancel(playback_handle)
        except Exception as error:
            with self._lock:
                if generation == self._generation:
                    self.state = VocalExerciseState.IDLE
                    self.active_reference = None
                    self._playback_handle = None
                    self.last_error = str(error)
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
                if not getattr(self.audio_engine, "is_running", True):
                    raise RuntimeError("Audio input is not running.")
                self.session.begin_exercise(self.active_reference.to_session_plan())
                self.audio_engine.set_vocal_analysis_listener(self._record_analysis)
            except Exception as error:
                logger.exception("Could not start the Vocal Trainer capture session.")
                try:
                    self.audio_engine.set_vocal_analysis_listener(None)
                except Exception:
                    logger.exception("Could not detach the failed vocal listener.")
                try:
                    self.session.cancel_exercise()
                except RuntimeError:
                    pass
                self.state = VocalExerciseState.IDLE
                self.active_reference = None
                self._playback_handle = None
                self.last_error = str(error)
                state = VocalExerciseState.IDLE
            else:
                self._playback_handle = None
                self.last_error = None
                self.state = VocalExerciseState.RECORDING
                state = VocalExerciseState.RECORDING

        self._notify_state_change(state)

    def _on_reference_error(self, generation: int, error: Exception) -> None:
        """Return to idle when the shared synth cannot play the reference."""
        with self._lock:
            if (
                generation != self._generation
                or self.state != VocalExerciseState.PLAYING_REFERENCE
            ):
                return
            self.state = VocalExerciseState.IDLE
            self.active_reference = None
            self._playback_handle = None
            self.last_error = str(error)
        logger.error("Vocal reference playback failed: %s", error)
        self._notify_state_change(VocalExerciseState.IDLE)

    def _record_analysis(self, result: VocalPitchAnalysis) -> None:
        """Store already-computed analysis from the shared AudioEngine worker."""
        with self._lock:
            if self.state != VocalExerciseState.RECORDING:
                return
            try:
                self.session.record_analysis(result)
            except (RuntimeError, TypeError, ValueError):
                logger.exception("Could not record a vocal analysis frame.")
                return
            generation = self._generation

        if self.on_analysis is not None:

            def notify() -> None:
                with self._lock:
                    if (
                        generation != self._generation
                        or self.state != VocalExerciseState.RECORDING
                    ):
                        return
                try:
                    self.on_analysis(result)
                except Exception:
                    logger.exception("Vocal Trainer analysis callback failed.")

            try:
                if self.callback_dispatcher is None:
                    notify()
                else:
                    self.callback_dispatcher(notify)
            except Exception:
                logger.exception("Could not dispatch Vocal Trainer analysis callback.")

    def finish_exercise(self) -> VocalExerciseScore:
        """Detach capture, score the attempt, and preserve consistent state."""
        failure = None
        score = None
        with self._lock:
            if (
                self.state != VocalExerciseState.RECORDING
                or self.active_reference is None
            ):
                raise RuntimeError("No vocal exercise is currently recording.")

            # Invalidate callbacks already queued for the UI before ending capture.
            self._generation += 1
            try:
                self.audio_engine.set_vocal_analysis_listener(None)
            except Exception as error:
                failure = error
                logger.exception("Could not detach the Vocal Trainer listener.")

            try:
                attempt = self.session.finish_exercise()
                self.last_attempt = attempt
                if failure is None:
                    score = score_vocal_attempt(attempt, self.active_reference)
            except Exception as error:
                failure = error

            if failure is not None:
                try:
                    self.session.cancel_exercise()
                except RuntimeError:
                    pass
                self.state = VocalExerciseState.IDLE
                self.active_reference = None
                self.last_error = str(failure)
            else:
                self.last_score = score
                score_key = (self.level, score.exercise_type)
                self.exercise_scores[score_key] = max(
                    self.exercise_scores.get(score_key, 0.0),
                    score.overall_score,
                )
                self.state = VocalExerciseState.SCORED
                self.last_error = None

        if failure is not None:
            self._notify_state_change(VocalExerciseState.IDLE)
            raise failure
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
            playback_handle = self._playback_handle
            self._playback_handle = None
            if self.state == VocalExerciseState.RECORDING:
                try:
                    self.audio_engine.set_vocal_analysis_listener(None)
                except Exception:
                    logger.exception("Could not detach the cancelled vocal listener.")
                try:
                    self.session.cancel_exercise()
                except Exception:
                    logger.exception("Could not cancel the active vocal session.")
            self.active_reference = None
            self.state = VocalExerciseState.CANCELLED

        if playback_handle is not None:
            try:
                self.reference_player.cancel(playback_handle)
            except Exception:
                logger.exception("Could not cancel the queued vocal reference.")
        self._notify_state_change(VocalExerciseState.CANCELLED)

    def assess_level(
        self,
        exercise_scores: Mapping[VocalExerciseType, float] | None = None,
    ) -> VocalAssessmentResult:
        """Evaluate required scores, optionally restricting assessment to saved results.

        The view supplies persisted best scores so a completed attempt that failed
        to save cannot unlock progression.
        """
        with self._lock:
            if self.state in (
                VocalExerciseState.PLAYING_REFERENCE,
                VocalExerciseState.RECORDING,
            ):
                raise RuntimeError("Finish or cancel the active exercise first.")

            level_scores = (
                {
                    exercise_type: score
                    for (level, exercise_type), score in self.exercise_scores.items()
                    if level == self.level
                }
                if exercise_scores is None
                else dict(exercise_scores)
            )
            return evaluate_vocal_assessment(
                self.level,
                level_scores,
                unlocked_level=self.unlocked_level,
            )

    def _notify_state_change(self, state: VocalExerciseState) -> None:
        """Dispatch presentation callbacks without touching UI from audio threads."""
        if self.on_state_change is None:
            return

        with self._lock:
            generation = self._generation

        def notify() -> None:
            with self._lock:
                if generation != self._generation or state != self.state:
                    return
            try:
                self.on_state_change(state)
            except Exception:
                logger.exception("Vocal Trainer state callback failed.")

        try:
            if self.callback_dispatcher is None:
                notify()
            else:
                self.callback_dispatcher(notify)
        except Exception:
            logger.exception("Could not dispatch Vocal Trainer state callback.")
