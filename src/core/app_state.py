# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Store the shared application state used by all Bragi views."""

import time
from collections.abc import Callable
from enum import Enum
from typing import Optional

from pydantic import BaseModel

from domain.gamification_policy import (
    SYSTEM_BADGES,
    GamificationPolicy,
    HeroBossProgress,
)
from domain.instrument_definitions import InstrumentConfiguration
from storage.db_manager import DatabaseManager, HeroBossData, UserProfileData


class ActiveViewMode(str, Enum):
    HOME = "HOME"
    TRAINER = "TRAINER"
    TUNER = "TUNER"
    EAR_TRAINING = "EAR_TRAINING"
    ANALYTICS = "ANALYTICS"
    STUDY = "STUDY"
    VOCAL_TRAINER = "VOCAL_TRAINER"
    KEYBOARD = "STUDY"  # Backward-compatible alias for existing callers.


class TrainerSubMode(str, Enum):
    SINGLE_NOTE = "SINGLE_NOTE"
    STRUMMED_CHORD = "STRUMMED_CHORD"
    ARPEGGIO_CHORD = "ARPEGGIO_CHORD"
    SCALE_RECOGNITION = "SCALE_RECOGNITION"


class LivePitch(BaseModel):
    """Container model for real-time DSP pitch detection results."""

    frequency: float = 0.0
    note_name: str = "--"
    pitch_class: int = -1
    midi_number: int = -1
    cents_deviation: float = 0.0
    is_in_tune: bool = False
    is_silent: bool = True
    rms_level: float = 0.0


class AppState:
    """Singleton observable state container for the entire application."""

    _instance: Optional["AppState"] = None

    def __init__(self) -> None:
        self.current_view: ActiveViewMode = ActiveViewMode.HOME
        self.trainer_mode: TrainerSubMode = TrainerSubMode.SINGLE_NOTE
        self.study_instrument_mode: str = "Keyboard"
        self.keyboard_key_count: int = 61
        self.study_material_type: str = "Single Notes"
        self.study_root_note: str = "C"
        self.study_material_quality: str = "Major"
        self.study_pitch_classes: set[int] = {0}
        self.study_root_midi_number: int = 60
        self.study_trainer_request: bool = False

        self.target_note_name: str = "E4"
        self.target_midi_number: int = 64
        self.target_string_num: int = 1
        self.target_chord_name: str = "C Major"
        self.target_chord_pcs: set[int] = {0, 4, 7}  # C, E, G
        self.target_scale_name: str = "C Major"

        self.live_pitch: LivePitch = LivePitch()

        # Timing and note-hold settings.
        self.hold_duration_sec: float = 0.8
        self.target_start_time: float = time.time()

        # Database and progress data.
        self.db = DatabaseManager.get_instance()
        self.active_player_id: int = self.db.get_active_player_id()

        self._view_listeners: list[Callable[[], None]] = []
        self._pitch_listeners: list[Callable[[], None]] = []
        self._gamification_listeners: list[Callable[[], None]] = []

        self._load_player_data()

    def _load_player_data(self) -> None:
        """Load profile and progression data for the active player."""
        player_id = self.active_player_id

        self.instrument_configuration: InstrumentConfiguration = (
            self.db.get_instrument_configuration(player_id=player_id)
        )

        self.user_profile: UserProfileData = self.db.get_user_profile(
            player_id=player_id
        )
        self.unlocked_badge_ids: set[str] = self.db.get_unlocked_badge_ids(
            player_id=player_id
        )

        boss_data = self.db.get_hero_boss_progress(player_id=player_id)

        self.hero_boss = HeroBossProgress(
            consecutive_notes_under_2s=boss_data.consecutive_notes,
            consecutive_chords_under_2s=boss_data.consecutive_chords,
            consecutive_arpeggios_under_2s=boss_data.consecutive_arpeggios,
        )

    def set_study_instrument_mode(self, mode: str) -> None:
        """Select the instrument family shown in the Study view."""
        if mode not in ("Keyboard", "Fretboard"):
            raise ValueError("Study instrument mode must be Keyboard or Fretboard.")
        if self.study_instrument_mode != mode:
            self.study_instrument_mode = mode
            self.notify_view_changed()

    def set_keyboard_key_count(self, key_count: int) -> None:
        """Set the active keyboard layout for Study."""
        from domain.keyboard_definitions import get_keyboard_configuration

        configuration = get_keyboard_configuration(key_count)
        if self.keyboard_key_count != configuration.key_count:
            self.keyboard_key_count = configuration.key_count
            self.notify_view_changed()

    def set_study_material(
        self,
        material_type: str,
        root_note: str,
        quality: str,
        pitch_classes: set[int],
        root_midi_number: int,
    ) -> None:
        """Store the material currently explored in Study."""
        if material_type not in ("Single Notes", "Scales", "Chords", "Arpeggios"):
            raise ValueError("Unsupported Study material type.")
        if not isinstance(pitch_classes, set) or any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or not 0 <= value <= 11
            for value in pitch_classes
        ):
            raise ValueError("Study pitch classes must be a set from 0 to 11.")
        if (
            not isinstance(root_midi_number, int)
            or isinstance(root_midi_number, bool)
            or not 0 <= root_midi_number <= 127
        ):
            raise ValueError("Study root MIDI number must be from 0 to 127.")
        from domain.music_theory import MusicTheory

        if not isinstance(
            root_note, str
        ) or root_midi_number % 12 != MusicTheory.note_to_pitch_class(root_note):
            raise ValueError("Study root note and MIDI number must match.")
        self.study_material_type = material_type
        self.study_root_note = root_note
        self.study_material_quality = quality
        self.study_pitch_classes = set(pitch_classes)
        self.study_root_midi_number = root_midi_number

    def prepare_trainer_from_study(self) -> None:
        """Transfer the current Study selection into the existing Trainer."""
        from domain.chord_definitions import get_chord_pitch_classes
        from domain.music_theory import MusicTheory
        from domain.scale_definitions import ScaleDefinition, ScaleType

        material = self.study_material_type
        if material == "Single Notes":
            self.trainer_mode = TrainerSubMode.SINGLE_NOTE
            self.target_midi_number = self.study_root_midi_number
            self.target_note_name = MusicTheory.midi_number_to_note_name(
                self.study_root_midi_number
            )
        elif material == "Scales":
            self.trainer_mode = TrainerSubMode.SCALE_RECOGNITION
            self.target_scale_name = (
                f"{self.study_root_note} {self.study_material_quality}"
            )
            definition = ScaleDefinition(
                self.study_root_note,
                ScaleType(self.study_material_quality),
            )
            self.study_pitch_classes = set(definition.pitch_classes)
            self.target_midi_number = self.study_root_midi_number
            self.target_note_name = MusicTheory.midi_number_to_note_name(
                self.study_root_midi_number
            )
        else:
            self.trainer_mode = (
                TrainerSubMode.STRUMMED_CHORD
                if material == "Chords"
                else TrainerSubMode.ARPEGGIO_CHORD
            )
            self.target_chord_name = (
                f"{self.study_root_note} {self.study_material_quality}"
            )
            self.target_chord_pcs = set(
                get_chord_pitch_classes(
                    self.study_root_note,
                    self.study_material_quality,
                )
            )
        self.study_trainer_request = True
        self.reset_target_timer()
        self.set_view(ActiveViewMode.TRAINER)

    def set_instrument_configuration(
        self,
        configuration: InstrumentConfiguration,
    ) -> None:
        """Save and activate an instrument configuration for the active player."""

        if not isinstance(configuration, InstrumentConfiguration):
            raise TypeError("configuration must be an InstrumentConfiguration.")

        self.db.save_instrument_configuration(
            configuration,
            player_id=self.active_player_id,
        )

        self.instrument_configuration = configuration
        self.reset_target_timer()
        self.notify_view_changed()

    def switch_player(self, player_id: int) -> bool:
        """
        Switch the active player and reload their progression.

        Returns True when the active player changes, otherwise False.
        Raises ValueError if the requested player does not exist.
        """
        if player_id == self.active_player_id:
            return False

        # Validate and persist the selection before changing application state.
        self.db.set_active_player_id(player_id)

        self.active_player_id = player_id
        self._load_player_data()

        self.reset_target_timer()
        self.notify_gamification_changed()
        self.notify_view_changed()

        return True

    def reset_player_progress(self, player_id: int | None = None) -> None:
        """Reset one player's progress and refresh state if they are active."""

        target_player_id = self.active_player_id if player_id is None else player_id

        self.db.reset_player_progress(player_id=target_player_id)

        # Do not disturb the currently active player's state when
        # resetting another player.
        if target_player_id != self.active_player_id:
            return

        self._load_player_data()
        self.reset_target_timer()
        self.notify_gamification_changed()
        self.notify_view_changed()

    def rename_player(self, player_id: int, name: str) -> None:
        """Rename a player without affecting their progression."""
        self.db.rename_player(player_id, name)

        # Refresh in-memory state if the active player was renamed.
        if player_id == self.active_player_id:
            self._load_player_data()

        self.notify_view_changed()

    def delete_player(self, player_id: int) -> int:
        """
        Delete a player and refresh application state if necessary.

        Returns the resulting active player ID.
        """
        previous_active_id = self.active_player_id

        new_active_id = self.db.delete_player(player_id)

        if player_id == previous_active_id:
            self.active_player_id = new_active_id
            self._load_player_data()
            self.reset_target_timer()
            self.notify_gamification_changed()

        self.notify_view_changed()

        return new_active_id

    @classmethod
    def get_instance(cls) -> "AppState":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def subscribe_view(self, listener: Callable[[], None]) -> None:
        if listener not in self._view_listeners:
            self._view_listeners.append(listener)

    def subscribe_pitch(self, listener: Callable[[], None]) -> None:
        if listener not in self._pitch_listeners:
            self._pitch_listeners.append(listener)

    def unsubscribe_pitch(self, listener: Callable[[], None]) -> None:
        """Remove a pitch listener when its UI component is dismissed."""
        try:
            self._pitch_listeners.remove(listener)
        except ValueError:
            pass

    def subscribe_gamification(self, listener: Callable[[], None]) -> None:
        if listener not in self._gamification_listeners:
            self._gamification_listeners.append(listener)

    def add_gamification_listener(self, listener: Callable[[], None]) -> None:
        """Register a listener for gamification state changes."""
        self.subscribe_gamification(listener)

    def notify_view_changed(self) -> None:
        for listener in list(self._view_listeners):
            try:
                listener()
            except Exception:
                pass

    def notify_pitch_changed(self) -> None:
        for listener in list(self._pitch_listeners):
            try:
                listener()
            except Exception:
                pass

    def notify_gamification_changed(self) -> None:
        for listener in list(self._gamification_listeners):
            try:
                listener()
            except Exception:
                pass

    def set_view(self, view: ActiveViewMode) -> None:
        if self.current_view != view:
            self.current_view = view
            self.notify_view_changed()

    def set_trainer_mode(self, mode: TrainerSubMode) -> None:
        self.trainer_mode = mode
        self.reset_target_timer()
        self.notify_view_changed()

    def set_hold_duration(self, seconds: float) -> None:
        self.hold_duration_sec = max(0.2, min(3.0, seconds))

    def update_live_pitch(self, pitch: LivePitch) -> None:
        self.live_pitch = pitch
        self.notify_pitch_changed()

    def reset_target_timer(self) -> None:
        self.target_start_time = time.time()

    # Record practice results and update progress.

    def record_attempt(self, is_correct: bool, target_name: str) -> int:
        """Persist one practice result before changing in-memory progress."""
        now = time.time()
        response_time = max(0.1, now - self.target_start_time)

        next_streak = self.user_profile.current_streak + 1 if is_correct else 0
        xp_earned = GamificationPolicy.calculate_attempt_xp(
            is_correct=is_correct,
            response_time_sec=response_time,
            streak=next_streak,
        )
        next_total_xp = self.user_profile.total_xp + xp_earned
        next_profile = UserProfileData(
            total_xp=next_total_xp,
            user_level=GamificationPolicy.calculate_level(next_total_xp),
            current_streak=next_streak,
            last_practice_date=time.strftime("%Y-%m-%d"),
        )

        next_boss = None
        if self.current_view == ActiveViewMode.TRAINER:
            notes = self.hero_boss.consecutive_notes_under_2s
            chords = self.hero_boss.consecutive_chords_under_2s
            arpeggios = self.hero_boss.consecutive_arpeggios_under_2s

            if self.trainer_mode == TrainerSubMode.SINGLE_NOTE:
                notes = notes + 1 if is_correct and response_time <= 2.0 else 0
            elif self.trainer_mode == TrainerSubMode.STRUMMED_CHORD:
                chords = chords + 1 if is_correct and response_time <= 2.0 else 0
            elif self.trainer_mode == TrainerSubMode.ARPEGGIO_CHORD:
                arpeggios = arpeggios + 1 if is_correct and response_time <= 2.0 else 0

            next_boss = HeroBossProgress(
                consecutive_notes_under_2s=notes,
                consecutive_chords_under_2s=chords,
                consecutive_arpeggios_under_2s=arpeggios,
                target_required_per_stage=(self.hero_boss.target_required_per_stage),
            )

        self.db.record_practice_attempt(
            total_xp=next_profile.total_xp,
            user_level=next_profile.user_level,
            current_streak=next_profile.current_streak,
            last_practice_date=next_profile.last_practice_date,
            view_mode=self.current_view.value,
            trainer_submode=self.trainer_mode.value,
            target_name=target_name,
            response_time_sec=response_time,
            is_correct=is_correct,
            xp_earned=xp_earned,
            player_id=self.active_player_id,
            hero_boss=(
                HeroBossData(
                    consecutive_notes=next_boss.consecutive_notes_under_2s,
                    consecutive_chords=next_boss.consecutive_chords_under_2s,
                    consecutive_arpeggios=(next_boss.consecutive_arpeggios_under_2s),
                )
                if next_boss is not None
                else None
            ),
        )

        # Apply state changes only after the database transaction commits.
        self.user_profile = next_profile
        if next_boss is not None:
            self.hero_boss = next_boss
        self.reset_target_timer()

        self._evaluate_badges()
        self.notify_gamification_changed()

        return xp_earned

    def record_ear_training_attempt(
        self,
        is_correct: bool,
        target_name: str,
        response_time_sec: float,
        level: int,
        exercise_type: str,
        target_answer: str,
        submitted_answer: str,
        replay_count: int,
    ) -> int:
        """Atomically persist an Ear Training result and profile progress."""
        next_streak = self.user_profile.current_streak + 1 if is_correct else 0
        xp_earned = GamificationPolicy.calculate_attempt_xp(
            is_correct=is_correct,
            response_time_sec=response_time_sec,
            streak=next_streak,
        )
        next_total_xp = self.user_profile.total_xp + xp_earned
        next_profile = UserProfileData(
            total_xp=next_total_xp,
            user_level=GamificationPolicy.calculate_level(next_total_xp),
            current_streak=next_streak,
            last_practice_date=time.strftime("%Y-%m-%d"),
        )

        self.db.record_ear_training_attempt(
            total_xp=next_profile.total_xp,
            user_level=next_profile.user_level,
            current_streak=next_profile.current_streak,
            last_practice_date=next_profile.last_practice_date,
            view_mode=self.current_view.value,
            trainer_submode=self.trainer_mode.value,
            target_name=target_name,
            response_time_sec=response_time_sec,
            is_correct=is_correct,
            xp_earned=xp_earned,
            level=level,
            exercise_type=exercise_type,
            target_answer=target_answer,
            submitted_answer=submitted_answer,
            replay_count=replay_count,
            player_id=self.active_player_id,
        )

        # Apply state changes only after the database transaction commits.
        self.user_profile = next_profile
        self.reset_target_timer()
        self._evaluate_badges()
        self.notify_gamification_changed()

        return xp_earned

    def unlock_badge(self, badge_id: str) -> bool:
        """Unlock an available badge and notify the UI when it is newly earned."""
        badge = next(
            (item for item in SYSTEM_BADGES if item.id == badge_id),
            None,
        )
        if badge is None or not badge.available:
            return False
        if badge_id in self.unlocked_badge_ids:
            return False
        if not self.db.unlock_badge(
            badge_id,
            player_id=self.active_player_id,
        ):
            return False
        self.unlocked_badge_ids.add(badge_id)
        self.notify_gamification_changed()
        return True

    def _evaluate_badges(self) -> None:
        """Unlock only badges whose requirements are backed by recorded data."""
        summary = self.db.get_analytics_summary(player_id=self.active_player_id)
        ear = (
            self.db.get_ear_training_analytics(player_id=self.active_player_id)
            if hasattr(self.db, "get_ear_training_analytics")
            else {}
        )

        trainer = summary.get("trainer_mode_breakdown", {})
        trainer_overall = summary.get("view_breakdown", {}).get("TRAINER", {})
        single = trainer.get(TrainerSubMode.SINGLE_NOTE.value, {})
        strummed = trainer.get(TrainerSubMode.STRUMMED_CHORD.value, {})
        arpeggio = trainer.get(TrainerSubMode.ARPEGGIO_CHORD.value, {})
        exercises = ear.get("exercise_breakdown", {})
        answers = ear.get("answer_breakdown", {})

        def answer_correct(exercise: str, answer: str) -> int:
            return answers.get(exercise, {}).get(answer, {}).get("correct", 0)

        def interval_answer_correct(interval_name: str) -> bool:
            return any(
                values.get("correct", 0) > 0
                and answer.rsplit(" - ", 1)[-1].strip() == interval_name
                for exercise in (
                    "melodic_interval",
                    "harmonic_interval",
                    "interval_identification",
                )
                for answer, values in answers.get(exercise, {}).items()
            )

        interval_names = (
            "Minor Second",
            "Major Second",
            "Minor Third",
            "Major Third",
            "Perfect Fourth",
            "Tritone",
            "Perfect Fifth",
            "Minor Sixth",
            "Major Sixth",
            "Minor Seventh",
            "Major Seventh",
            "Perfect Octave",
        )
        interval_attempts: dict[str, dict[str, int]] = {}
        for exercise in (
            "melodic_interval",
            "harmonic_interval",
            "interval_identification",
        ):
            for answer, values in answers.get(exercise, {}).items():
                interval_name = answer.rsplit(" - ", 1)[-1].strip()
                if interval_name in interval_names:
                    totals = interval_attempts.setdefault(
                        interval_name,
                        {"attempts": 0, "correct": 0},
                    )
                    totals["attempts"] += values.get("attempts", 0)
                    totals["correct"] += values.get("correct", 0)

        identified_intervals = {
            name
            for name, totals in interval_attempts.items()
            if totals["attempts"] > 0 and totals["correct"] == totals["attempts"]
        }

        interval_correct = sum(
            exercises.get(exercise, {}).get("correct", 0)
            for exercise in (
                "melodic_interval",
                "harmonic_interval",
                "interval_identification",
            )
        )
        single_pitch_correct = exercises.get("single_note", {}).get(
            "correct", 0
        ) + exercises.get("note_identification", {}).get("correct", 0)
        chord_quality_targets_met = (
            answer_correct("chord_quality", "Major") > 0
            and answer_correct("chord_quality", "Minor") > 0
        )
        seventh_chord_targets_met = (
            answer_correct("chord_quality", "Dominant 7th") > 0
            and answer_correct("chord_quality", "Major 7th") > 0
        )

        fastest_note = single.get("fastest_correct_sec")
        trainer_attempts = trainer_overall.get("attempts", 0)
        trainer_accuracy = trainer_overall.get("accuracy_percentage", 0.0)

        badge_checks = {
            # Trainer badges.
            "tr_b1": single.get("correct", 0) >= 1,
            "tr_b2": single.get("correct_under_3s", 0) >= 10,
            "tr_b3": strummed.get("correct", 0) >= 5,
            "tr_i1": single.get("correct_under_2s", 0) >= 15,
            "tr_i2": (strummed.get("correct", 0) + arpeggio.get("correct", 0)) >= 20,
            "tr_i3": arpeggio.get("correct", 0) >= 10,
            "tr_a1": (trainer_attempts >= 50 and trainer_accuracy >= 95.0),
            "tr_a2": fastest_note is not None and fastest_note < 1.0,
            "tr_a4": summary.get("recent_trainer_note_streak", 0) >= 25,
            # Ear Training badges.
            "et_b1": ear.get("total_attempts", 0) >= 1,
            "et_b2": interval_answer_correct("Major Third"),
            "et_b3": chord_quality_targets_met,
            "et_i1": interval_correct >= 15,
            "et_i2": seventh_chord_targets_met,
            "et_i3": single_pitch_correct >= 10,
            "et_a1": ear.get("recent_correct_streak", 0) >= 20,
            "et_a2": exercises.get("chord_inversion", {}).get("correct", 0) >= 10,
            "et_a3": ear.get("total_attempts", 0) >= 50,
            "et_a4": len(identified_intervals) == 12,
            # General progress badges.
            "an_b2": self.user_profile.total_xp >= 100,
            "an_b3": self.user_profile.current_streak >= 3,
            "an_i1": self.user_profile.user_level >= 5,
            "an_i3": summary.get("total_attempts", 0) >= 50,
            "an_a1": self.user_profile.user_level >= 10,
            "an_a3": self.user_profile.current_streak >= 14,
            "an_hero": self.hero_boss.is_boss_defeated,
        }

        available_ids = {badge.id for badge in SYSTEM_BADGES if badge.available}
        for badge_id, condition in badge_checks.items():
            if (
                badge_id in available_ids
                and condition
                and badge_id not in self.unlocked_badge_ids
            ):
                if self.db.unlock_badge(
                    badge_id,
                    player_id=self.active_player_id,
                ):
                    self.unlocked_badge_ids.add(badge_id)
