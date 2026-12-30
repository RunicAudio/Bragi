# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Manage Ear Training questions, playback, answers, and progress."""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from core.app_state import ActiveViewMode, AppState
from core.persistence_ports import EarTrainingPersistencePort
from domain.ear_training_engine import (
    LEVEL_EXERCISES,
    EarTrainingAnswerValidator,
    EarTrainingLevel,
    EarTrainingQuestion,
    EarTrainingQuestionGenerator,
    ExerciseType,
)
from dsp.sample_player import PlaybackHandle, SamplePlayer


@dataclass(frozen=True)
class EarTrainingSubmission:
    """Result of submitting an Ear Training answer."""

    submitted_answer: str
    is_correct: bool
    correct_answer: str
    response_time_sec: float
    replay_count: int
    xp_earned: int
    unlocked_level: int


class EarTrainingSession:
    """Manages one player's Ear Training session."""

    def __init__(
        self,
        app_state: AppState | None = None,
        sample_player: SamplePlayer | None = None,
        question_generator: EarTrainingQuestionGenerator | None = None,
        persistence_port: EarTrainingPersistencePort | None = None,
    ) -> None:
        self.app_state = app_state or AppState.get_instance()
        self.persistence = persistence_port or self.app_state.db

        self.sample_player = (
            sample_player
            if sample_player is not None
            else SamplePlayer.get_shared_instance()
        )
        self.question_generator = question_generator or EarTrainingQuestionGenerator()

        self.current_question: EarTrainingQuestion | None = None
        self.selected_exercise: ExerciseType | None = None
        self.replay_count = 0
        self.is_answered = False
        self.question_generation = 0
        self._question_started_at: float | None = None
        self.is_playback_pending = False
        self.is_playback_ready = False
        self.playback_error: str | None = None
        self.on_playback_state_change: Callable[[], None] | None = None
        self._playback_request_id = 0
        self._active_playback_handle: PlaybackHandle | None = None
        self._playback_lock = threading.Lock()

        self._loaded_player_id = self.app_state.active_player_id

        self._load_progress()
        self.new_question()

    # Load and update player progress.

    def _load_progress(self) -> None:
        progress = self.persistence.get_ear_training_progress(
            player_id=self._loaded_player_id
        )

        self.current_level = EarTrainingLevel(progress["current_level"])
        self.unlocked_level = progress["unlocked_level"]

        self.current_question = None
        self.selected_exercise = None
        self.replay_count = 0
        self.is_answered = False

    def refresh_player(self) -> bool:
        """Reload progress if the active player has changed."""

        active_player_id = self.app_state.active_player_id

        if active_player_id == self._loaded_player_id:
            return False

        self._loaded_player_id = active_player_id
        self._load_progress()
        self.new_question()

        return True

    @property
    def available_exercises(self) -> tuple[ExerciseType, ...]:
        return LEVEL_EXERCISES.get(self.current_level, ())

    def select_level(self, level: EarTrainingLevel | int) -> EarTrainingQuestion:
        """Select a level that has an implemented curriculum."""

        self.refresh_player()

        if isinstance(level, bool):
            raise ValueError("Level must be an integer between 1 and 4.")

        try:
            selected_level = EarTrainingLevel(level)
        except (ValueError, TypeError):
            raise ValueError("Invalid Ear Training level.") from None

        if selected_level not in LEVEL_EXERCISES:
            raise ValueError("This level is not implemented yet.")

        self.current_level = selected_level
        self.selected_exercise = None

        self.persistence.update_ear_training_progress(
            current_level=self.current_level.value,
            unlocked_level=self.unlocked_level,
            player_id=self._loaded_player_id,
        )

        return self.new_question()

    def select_exercise(
        self,
        exercise_type: ExerciseType,
    ) -> EarTrainingQuestion:
        """Select an exercise available at the current level."""

        self.refresh_player()

        if not isinstance(exercise_type, ExerciseType):
            raise TypeError("exercise_type must be an ExerciseType.")

        if exercise_type not in self.available_exercises:
            raise ValueError(
                f"{exercise_type.value} is not available "
                f"at level {self.current_level.value}."
            )

        self.selected_exercise = exercise_type

        return self.new_question()

    # Create and manage questions.

    def new_question(self) -> EarTrainingQuestion:
        """Generate a new question and reset its session state."""

        self.refresh_player()
        self._invalidate_playback()

        question = self.question_generator.generate(
            level=self.current_level,
            exercise_type=self.selected_exercise,
        )

        introductory_exercises = (
            ExerciseType.SINGLE_NOTE,
            ExerciseType.MELODIC_INTERVAL,
        )

        if (
            self.current_level == EarTrainingLevel.FOUNDATIONS
            and question.exercise_type in introductory_exercises
        ):
            attempts = self.persistence.get_ear_training_attempts(
                player_id=self._loaded_player_id,
                level=self.current_level.value,
                exercise_type=question.exercise_type.value,
                limit=25,
            )

            if len(attempts) < 25:
                question = self.question_generator.limit_answer_options(
                    question,
                    max_options=4,
                )

        self.current_question = question

        self.replay_count = 0
        self.is_answered = False
        self.question_generation += 1
        self._question_started_at = None
        self.is_playback_pending = False
        self.is_playback_ready = False
        self.playback_error = None

        return self.current_question

    # Play and replay question audio.

    def _notify_playback_state_change(self) -> None:
        """Notify the view after playback state changes."""

        callback = self.on_playback_state_change
        if callback is not None:
            try:
                callback()
            except Exception:
                # A closing view must not interrupt the shared audio worker.
                pass

    def cancel_playback(self) -> None:
        """Cancel queued question audio and invalidate its callbacks.

        Audio that has already started is allowed to finish naturally. Its
        completion and error callbacks are ignored after this method returns.
        """
        self._invalidate_playback()

    def _invalidate_playback(self) -> None:
        """Invalidate old callbacks without interrupting audio already playing."""

        with self._playback_lock:
            self._playback_request_id += 1
            handle = self._active_playback_handle
            self._active_playback_handle = None
            self.is_playback_pending = False
            self.is_playback_ready = False
            self.playback_error = None
            self._question_started_at = None

        if handle is not None:
            handle.cancel()

    def _finish_playback(
        self,
        request_id: int,
        generation: int,
        error: Exception | None = None,
    ) -> None:
        """Apply a callback only when it belongs to the active request."""

        with self._playback_lock:
            if (
                request_id != self._playback_request_id
                or generation != self.question_generation
                or self.is_answered
            ):
                return

            self._active_playback_handle = None
            self.is_playback_pending = False
            if error is None:
                self.is_playback_ready = True
                self.playback_error = None
                self._question_started_at = time.time()
            else:
                self.is_playback_ready = False
                self.playback_error = str(error)
                self._question_started_at = None

        if error is None:
            self.app_state.reset_target_timer()
        self._notify_playback_state_change()

    def play_question(self) -> None:
        """Play the current question without counting it as a manual replay."""

        if self.refresh_player():
            raise RuntimeError(
                "The active player changed. Review the new question before continuing."
            )
        if self.current_question is None:
            raise RuntimeError("There is no active question.")
        if self.is_answered:
            raise RuntimeError("The current question has already been answered.")
        self._play_current_question()

    def replay(self) -> None:
        """Replay the current question and count a manual replay."""

        if self.refresh_player():
            raise RuntimeError(
                "The active player changed. Review the new question before continuing."
            )
        if self.current_question is None:
            raise RuntimeError("There is no active question.")
        if self.is_answered:
            raise RuntimeError("The current question has already been answered.")
        self._play_current_question()
        self.replay_count += 1

    def _play_current_question(self) -> None:
        """Queue exercise audio and wait for completion or failure."""

        question = self.current_question
        if question is None:
            raise RuntimeError("There is no active question.")

        with self._playback_lock:
            if self.is_playback_pending:
                raise RuntimeError("Question audio is already playing.")
            old_handle = self._active_playback_handle
            self._active_playback_handle = None
            self._playback_request_id += 1
            request_id = self._playback_request_id
            generation = self.question_generation
            self.is_playback_pending = True
            self.is_playback_ready = False
            self.playback_error = None
            self._question_started_at = None

        if old_handle is not None:
            old_handle.cancel()
        self._notify_playback_state_change()

        def completed() -> None:
            self._finish_playback(request_id, generation)

        def failed(error: Exception) -> None:
            self._finish_playback(request_id, generation, error)

        notes = list(question.midi_notes)
        try:
            if question.exercise_type in (
                ExerciseType.SINGLE_NOTE,
                ExerciseType.NOTE_IDENTIFICATION,
            ):
                handle = self.sample_player.play_midi_note(
                    notes[0],
                    duration_sec=1.2,
                    on_complete=completed,
                    on_error=failed,
                )
            elif question.exercise_type in (
                ExerciseType.MELODIC_INTERVAL,
                ExerciseType.INTERVAL_IDENTIFICATION,
                ExerciseType.COMPOUND_INTERVAL,
            ):
                handle = self.sample_player.play_melodic_interval(
                    notes[0],
                    notes[1],
                    duration_sec=0.65,
                    gap_sec=0.25,
                    on_complete=completed,
                    on_error=failed,
                )
            elif question.exercise_type == ExerciseType.CHORD_ARPEGGIO:
                handle = self.sample_player.play_midi_sequence(
                    notes,
                    note_duration_sec=0.32,
                    gap_sec=0.06,
                    on_complete=completed,
                    on_error=failed,
                )
            elif question.exercise_type == ExerciseType.HARMONIC_INTERVAL:
                handle = self.sample_player.play_midi_notes(
                    notes,
                    duration_sec=1.2,
                    on_complete=completed,
                    on_error=failed,
                )
            elif question.exercise_type in (
                ExerciseType.CHORD_QUALITY,
                ExerciseType.CHORD_IDENTIFICATION,
                ExerciseType.CHORD_INVERSION,
            ):
                handle = self.sample_player.play_midi_notes(
                    notes,
                    duration_sec=1.5,
                    on_complete=completed,
                    on_error=failed,
                )
            else:
                raise ValueError(f"Unsupported exercise type: {question.exercise_type}")
        except Exception as error:
            self._finish_playback(request_id, generation, error)
            raise

        with self._playback_lock:
            if (
                request_id == self._playback_request_id
                and generation == self.question_generation
                and self.is_playback_pending
            ):
                self._active_playback_handle = handle
            elif handle is not None:
                handle.cancel()

    # Check answers and save results.

    def submit_answer(self, submitted_answer: str) -> EarTrainingSubmission:
        """Validate and record one answer."""

        if self.refresh_player():
            raise RuntimeError(
                "The active player changed. Review the new question before answering."
            )

        if self.current_question is None:
            raise RuntimeError("There is no active question.")

        if self.is_answered:
            raise RuntimeError("This question has already been answered.")
        if self.is_playback_pending:
            raise RuntimeError(
                "Wait for the question audio to finish before answering."
            )
        if not self.is_playback_ready or self._question_started_at is None:
            raise RuntimeError("Listen to the question audio before answering.")

        if not isinstance(submitted_answer, str):
            raise TypeError("Submitted answer must be a string.")

        question = self.current_question

        is_correct = EarTrainingAnswerValidator.validate(
            question,
            submitted_answer,
        )

        response_time = (
            max(0.1, time.time() - self._question_started_at)
            if self._question_started_at is not None
            else 0.1
        )

        # Save this attempt under the Ear Training view.
        if self.app_state.current_view != ActiveViewMode.EAR_TRAINING:
            self.app_state.set_view(ActiveViewMode.EAR_TRAINING)

        xp_earned = self.app_state.record_ear_training_attempt(
            is_correct=is_correct,
            target_name=f"Ear: {question.target_answer}",
            response_time_sec=response_time,
            level=question.level.value,
            exercise_type=question.exercise_type.value,
            target_answer=question.target_answer,
            submitted_answer=submitted_answer.strip(),
            replay_count=self.replay_count,
        )

        self.is_answered = True
        self._notify_playback_state_change()

        self._evaluate_progression()

        return EarTrainingSubmission(
            submitted_answer=submitted_answer.strip(),
            is_correct=is_correct,
            correct_answer=question.target_answer,
            response_time_sec=response_time,
            replay_count=self.replay_count,
            xp_earned=xp_earned,
            unlocked_level=self.unlocked_level,
        )

    # Check whether the player can unlock the next level.

    def _evaluate_progression(self) -> None:
        """Unlock the next level after 20 attempts at 80% accuracy."""

        level = self.current_level.value

        if level >= 4:
            return

        attempts = self.persistence.get_ear_training_attempts(
            player_id=self._loaded_player_id,
            limit=20,
            level=level,
        )

        if len(attempts) < 20:
            return

        correct_count = sum(1 for attempt in attempts if attempt["is_correct"])

        if correct_count >= 16:
            self.unlocked_level = max(
                self.unlocked_level,
                level + 1,
            )

        self.persistence.update_ear_training_progress(
            current_level=self.current_level.value,
            unlocked_level=self.unlocked_level,
            player_id=self._loaded_player_id,
        )
