# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/core/ear_training_session.py
================================
Coordinates Ear Training questions, playback, answer validation,
attempt recording, and level progression.
"""

import time
from dataclasses import dataclass
from typing import Optional

from core.app_state import ActiveViewMode, AppState
from domain.ear_training_engine import (
    EarTrainingAnswerValidator,
    EarTrainingLevel,
    EarTrainingQuestion,
    EarTrainingQuestionGenerator,
    ExerciseType,
    LEVEL_EXERCISES,
)
from dsp.sample_player import SamplePlayer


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
        app_state: Optional[AppState] = None,
        sample_player: Optional[SamplePlayer] = None,
        question_generator: Optional[EarTrainingQuestionGenerator] = None,
    ) -> None:
        self.app_state = app_state or AppState.get_instance()
        self.db = self.app_state.db

        self.sample_player = sample_player or SamplePlayer()
        self.question_generator = (
            question_generator or EarTrainingQuestionGenerator()
        )

        self.current_question: Optional[EarTrainingQuestion] = None
        self.selected_exercise: Optional[ExerciseType] = None
        self.replay_count = 0
        self.is_answered = False
        self.question_generation = 0
        self._question_started_at: Optional[float] = None

        self._loaded_player_id = self.app_state.active_player_id

        self._load_progress()
        self.new_question()

    # ------------------------------------------------------------------
    # Player and progress management
    # ------------------------------------------------------------------

    def _load_progress(self) -> None:
        progress = self.db.get_ear_training_progress(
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
        """Select an unlocked level that has an implemented curriculum."""

        self.refresh_player()

        if isinstance(level, bool):
            raise ValueError("Level must be an integer between 1 and 4.")

        try:
            selected_level = EarTrainingLevel(level)
        except (ValueError, TypeError):
            raise ValueError("Invalid Ear Training level.") from None

        # if selected_level.value > self.unlocked_level:
        #     raise ValueError("This level has not been unlocked.")

        if selected_level not in LEVEL_EXERCISES:
            raise ValueError("This level is not implemented yet.")

        self.current_level = selected_level
        self.selected_exercise = None

        self.db.update_ear_training_progress(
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

    # ------------------------------------------------------------------
    # Question lifecycle
    # ------------------------------------------------------------------

    def new_question(self) -> EarTrainingQuestion:
        """Generate a new question and reset its session state."""

        self.refresh_player()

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
            attempts = self.db.get_ear_training_attempts(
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

        return self.current_question

    # ------------------------------------------------------------------
    # Audio playback
    # ------------------------------------------------------------------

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

        generation = self.question_generation

        def playback_completed() -> None:
            if (
                generation == self.question_generation
                and not self.is_answered
            ):
                self._question_started_at = time.time()
                self.app_state.reset_target_timer()

        self._play_current_question(on_complete=playback_completed)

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

    def _play_current_question(self, on_complete=None) -> None:
        """Queue the exercise-specific audio for the active question."""

        question = self.current_question
        if question is None:
            raise RuntimeError("There is no active question.")

        notes = list(question.midi_notes)
        completion_options = (
            {"on_complete": on_complete}
            if on_complete is not None
            else {}
        )

        if question.exercise_type in (
            ExerciseType.SINGLE_NOTE,
            ExerciseType.NOTE_IDENTIFICATION,
        ):
            self.sample_player.play_midi_note(
                notes[0],
                duration_sec=1.2,
                **completion_options,
            )

        elif question.exercise_type in (
            ExerciseType.MELODIC_INTERVAL,
            ExerciseType.INTERVAL_IDENTIFICATION,
            ExerciseType.COMPOUND_INTERVAL,
        ):
            self.sample_player.play_melodic_interval(
                notes[0],
                notes[1],
                duration_sec=0.65,
                gap_sec=0.25,
                **completion_options,
            )

        elif question.exercise_type == ExerciseType.CHORD_ARPEGGIO:
            self.sample_player.play_midi_sequence(
                notes,
                note_duration_sec=0.32,
                gap_sec=0.06,
                **completion_options,
            )

        elif question.exercise_type == ExerciseType.HARMONIC_INTERVAL:
            self.sample_player.play_midi_notes(
                notes,
                duration_sec=1.2,
                **completion_options,
            )

        elif question.exercise_type in (
            ExerciseType.CHORD_QUALITY,
            ExerciseType.CHORD_IDENTIFICATION,
            ExerciseType.CHORD_INVERSION,
        ):
            self.sample_player.play_midi_notes(
                notes,
                duration_sec=1.5,
                **completion_options,
            )

        else:
            raise ValueError(
                f"Unsupported exercise type: {question.exercise_type}"
            )

    # ------------------------------------------------------------------
    # Answer submission
    # ------------------------------------------------------------------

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

        # Ensure general practice history records the correct view.
        if self.app_state.current_view != ActiveViewMode.EAR_TRAINING:
            self.app_state.set_view(ActiveViewMode.EAR_TRAINING)

        # Persist the detailed exercise record before AppState evaluates
        # badges and notifies analytics listeners.
        self.db.log_ear_training_attempt(
            level=question.level.value,
            exercise_type=question.exercise_type.value,
            target_answer=question.target_answer,
            submitted_answer=submitted_answer.strip(),
            is_correct=is_correct,
            response_time_sec=response_time,
            replay_count=self.replay_count,
            player_id=self._loaded_player_id,
        )

        if self._question_started_at is None:
            self.app_state.reset_target_timer()

        xp_earned = self.app_state.record_attempt(
            is_correct=is_correct,
            target_name=f"Ear: {question.target_answer}",
        )

        self.is_answered = True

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

    # ------------------------------------------------------------------
    # Level progression
    # ------------------------------------------------------------------

    def _evaluate_progression(self) -> None:
        """Unlock the next level after 20 attempts at 80% accuracy."""

        level = self.current_level.value

        if level >= 4:
            return

        attempts = self.db.get_ear_training_attempts(
            player_id=self._loaded_player_id,
            limit=20,
            level=level,
        )

        if len(attempts) < 20:
            return

        correct_count = sum(
            1 for attempt in attempts
            if attempt["is_correct"]
        )

        if correct_count >= 16:
            self.unlocked_level = max(
                self.unlocked_level,
                level + 1,
            )

        self.db.update_ear_training_progress(
            current_level=self.current_level.value,
            unlocked_level=self.unlocked_level,
            player_id=self._loaded_player_id,
        )



