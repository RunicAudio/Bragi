# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test the Vocal Trainer curriculum selection interface."""

from types import SimpleNamespace

import flet as ft

from core.app_state import ActiveViewMode
from core.vocal_exercise_controller import VocalExerciseState
from domain.vocal_progression import PASSING_SCORE
from domain.vocal_analysis_data import VocalPitchAnalysis
from domain.vocal_reference import (
    VocalRange,
    VocalRangePreset,
    VocalScaleDirection,
    VocalScaleLength,
    VocalScaleType,
)
from domain.vocal_training import (
    FRESHMAN_EXERCISES,
    VocalExerciseType,
    VocalistLevel,
    get_curriculum,
)
from ui.views.vocal_trainer_view import VocalTrainerView


class FakeVocalDatabase:
    def __init__(self):
        self.progress = {"current_level": 1, "unlocked_level": 1}
        self.best_scores = {}
        self.best_scores_by_level = {}
        self.saved_levels = []
        self.saved_attempts = []
        self.saved_assessments = []

    def record_vocal_exercise_attempt(self, **kwargs):
        self.saved_attempts.append(kwargs)
        level = kwargs["level"]
        score = kwargs["score"]
        saved = self.best_scores_by_level.setdefault(level, dict(self.best_scores))
        saved[score.exercise_type] = max(
            saved.get(score.exercise_type, 0.0),
            score.overall_score,
        )
        return len(self.saved_attempts)

    def record_vocal_assessment(self, result, player_id=None):
        self.saved_assessments.append((result, player_id))
        return len(self.saved_assessments)

    def get_vocal_training_progress(self, player_id=None):
        return dict(self.progress)

    def get_vocal_best_scores(self, level, player_id=None):
        return dict(self.best_scores_by_level.get(level, self.best_scores))

    def set_vocal_training_level(self, level, player_id=None):
        self.saved_levels.append((level, player_id))
        self.progress["current_level"] = int(level)


class FakeAppState:
    def __init__(self):
        self.db = FakeVocalDatabase()
        self.active_player_id = 1
        self.current_view = ActiveViewMode.VOCAL_TRAINER
        self._view_listeners = []

    def subscribe_view(self, listener):
        if listener not in self._view_listeners:
            self._view_listeners.append(listener)

    def notify_view_changed(self):
        for listener in list(self._view_listeners):
            listener()


def make_view(app_state=None):
    return VocalTrainerView(app_state=app_state or FakeAppState())


def test_exercise_instruction_panel_starts_with_selection_prompt():
    view = make_view()

    assert view.instruction_title.value == "Choose an exercise"
    assert view.instruction_task.value == "Select an exercise above to see what to do."
    workspace_row = view.exercise_workspace.content.controls[3]
    left_column = workspace_row.controls[0]

    assert view.instruction_panel in left_column.controls


def test_vocal_trainer_defaults_to_lower_voice_preset_and_range():
    view = make_view()

    assert view.voice_preset_dropdown.value == VocalRangePreset.MALE.value
    assert view.controller.reference_generator.vocal_range == VocalRange(48, 67)


def test_voice_preset_selection_updates_reference_generator():
    view = make_view()

    view._on_voice_preset_changed(
        SimpleNamespace(control=SimpleNamespace(value=VocalRangePreset.FEMALE.value))
    )

    assert view.selected_voice_preset == VocalRangePreset.FEMALE
    assert view.controller.reference_generator.vocal_range == VocalRange(55, 74)


def test_vocal_exercises_are_presented_in_a_circular_selector():
    view = make_view()

    assert isinstance(view.exercise_navigation, ft.Stack)
    assert view.exercise_navigation.width == 340
    assert view.exercise_navigation.height == 340
    assert set(view.exercise_buttons) == set(FRESHMAN_EXERCISES)
    assert view.selected_exercise is None
    assert view.start_button.disabled is True
    assert view.hub_label.value == "START"
    assert view.start_button in [
        control.content
        for control in view.exercise_navigation.controls
        if isinstance(control, ft.Container)
    ]


def test_exercise_circle_expands_to_fit_senior_level_buttons():
    view = make_view()

    view._select_level(VocalistLevel.SENIOR)

    navigation = view.exercise_navigation
    senior_exercise_count = len(
        get_curriculum(VocalistLevel.SENIOR).required_exercises
    )
    assert len(view.exercise_buttons) == senior_exercise_count
    assert navigation.width > 320
    assert navigation.height == navigation.width

    button_containers = [
        control
        for control in navigation.controls
        if isinstance(control, ft.Container)
        and control.content in view.exercise_buttons.values()
    ]
    assert len(button_containers) == senior_exercise_count

    for container in button_containers:
        assert container.left >= 0
        assert container.top >= 0
        assert container.left + container.content.width <= navigation.width
        assert container.top + container.content.height <= navigation.height

    hub_container = next(
        control
        for control in navigation.controls
        if isinstance(control, ft.Container) and control.content is view.start_button
    )
    assert hub_container.left == (navigation.width - view.start_button.width) / 2
    assert hub_container.top == (navigation.height - view.start_button.height) / 2


def test_vocal_trainer_places_curriculum_above_split_feedback_workspace():
    view = make_view()

    assert view.content.controls.index(
        view.curriculum_content
    ) < view.content.controls.index(view.exercise_workspace)
    workspace_row = view.exercise_workspace.content.controls[3]
    assert isinstance(workspace_row, ft.Row)
    assert len(workspace_row.controls) == 2
    assert isinstance(workspace_row.controls[0], ft.Column)
    assert isinstance(workspace_row.controls[1], ft.Container)
    assert workspace_row.controls[0].expand == 1
    assert workspace_row.controls[1].expand == 1
    assert workspace_row.wrap is False

    view._select_exercise(VocalExerciseType.PITCH_MATCHING)

    updated_row = view.exercise_workspace.content.controls[3]
    assert updated_row.controls[0].controls[0] is view.exercise_navigation
    assert view.curriculum_content in view.content.controls
    assert view.exercise_workspace in view.content.controls


def test_recording_timer_starts_and_resets_with_exercise_state():
    view = make_view()
    view.controller.state = VocalExerciseState.RECORDING

    view._handle_state_change(VocalExerciseState.RECORDING)

    assert view._recording_started_at is not None
    assert view.exercise_timer.value == "00:00"

    view.controller.state = VocalExerciseState.CANCELLED
    view._handle_state_change(VocalExerciseState.CANCELLED)

    assert view._recording_started_at is None
    assert view.exercise_timer.value == "00:00"


def test_live_pitch_feedback_shows_target_and_in_tune_status():
    view = make_view()
    view.controller.state = VocalExerciseState.RECORDING
    view._active_target_midi_notes = (69,)

    view._handle_analysis(
        VocalPitchAnalysis(
            frequency=440.0,
            midi_number=69,
            note_name="A4",
            confidence=0.95,
            is_voiced=True,
            pitch_stability_cents=3.0,
        )
    )

    assert view.live_note.value == "A4"
    assert view.target_pitch_text.value == "Target: A4"
    assert view.pitch_meter.value == 0.5
    assert view.pitch_direction_text.value == "IN TUNE  ·  +0 cents"


def test_live_pitch_feedback_indicates_when_voice_is_flat_or_sharp():
    view = make_view()
    view.controller.state = VocalExerciseState.RECORDING
    view._active_target_midi_notes = (69,)

    view._handle_analysis(
        VocalPitchAnalysis(
            frequency=440 * (2 ** (-25 / 1200)),
            midi_number=69,
            note_name="A4",
            confidence=0.95,
            is_voiced=True,
        )
    )

    assert view.pitch_meter.value < 0.5
    assert view.pitch_direction_text.value.startswith("LOW")


def test_selecting_an_exercise_updates_guidance_and_enables_start():
    view = make_view()
    exercise = FRESHMAN_EXERCISES[0]

    view._select_exercise(exercise)

    assert view.selected_exercise == exercise
    assert view.instruction_title.value == "How to do it: Pitch Matching"
    assert view.start_button.disabled is False
    assert view.hub_label.value == "START"


def test_selecting_scale_singing_reveals_scale_options():
    view = make_view()

    view._select_exercise(FRESHMAN_EXERCISES[-1])

    assert view.scale_settings_row.visible is True
    assert view.instruction_title.value == "How to do it: Scale Singing"


def test_each_freshman_exercise_displays_specific_instructions():
    from domain.vocal_training import VocalExerciseType

    view = make_view()
    cases = {
        VocalExerciseType.PITCH_MATCHING: (
            "How to do it: Pitch Matching",
            "Task: Listen to the reference note, then sing the same pitch when recording begins.",
            "Listen for:",
            "Focus:",
        ),
        VocalExerciseType.SUSTAINED_NOTE: (
            "How to do it: Sustained Notes",
            "Task: Match the reference note and hold it steadily for the exercise.",
            "Listen for:",
            "Focus:",
        ),
        VocalExerciseType.TWO_PITCH_MATCHING: (
            "How to do it: Two-Pitch Matching",
            "Task: Listen to both reference notes, then sing the two pitches in the same order.",
            "Listen for:",
            "Focus:",
        ),
        VocalExerciseType.SCALE_SINGING: (
            "How to do it: Scale Singing",
            "Task: Sing each note in the displayed scale, following the selected type, length, and direction.",
            "Listen for:",
            "Focus:",
        ),
    }

    view.controller.start_exercise = lambda exercise, **kwargs: SimpleNamespace(
        target_midi_notes=(60, 62, 64, 65, 67)
    )

    for exercise, expected in cases.items():
        view._start_exercise(exercise)
        assert view.instruction_title.value == expected[0]
        assert view.instruction_task.value == expected[1]
        assert view.instruction_listen.value.startswith(expected[2])
        assert view.instruction_focus.value.startswith(expected[3])


def test_scale_settings_are_available_and_hidden_until_scale_singing():
    view = make_view()

    assert view.scale_settings_row.visible is False
    assert view.scale_type_dropdown.value == VocalScaleType.MAJOR.value
    assert view.scale_length_dropdown.value == VocalScaleLength.FIVE_NOTE.value
    assert view.scale_direction_dropdown.value == VocalScaleDirection.ASCENDING.value

    view.controller.start_exercise = lambda exercise, **kwargs: SimpleNamespace(
        target_midi_notes=(60, 62, 64, 65, 67)
    )
    view._start_exercise(
        next(
            exercise
            for exercise in FRESHMAN_EXERCISES
            if exercise.value == "scale_singing"
        )
    )

    assert view.scale_settings_row.visible is True
    assert view.target_text.value == "Target notes: C4 · D4 · E4 · F4 · G4"


def test_scale_settings_are_forwarded_to_controller():
    view = make_view()
    captured = {}

    def start_exercise(exercise, **kwargs):
        captured["exercise"] = exercise
        captured.update(kwargs)
        return SimpleNamespace(target_midi_notes=(72, 70, 69, 67, 65))

    view.controller.start_exercise = start_exercise
    view.selected_scale_type = VocalScaleType.NATURAL_MINOR
    view.selected_scale_length = VocalScaleLength.FIVE_NOTE
    view.selected_scale_direction = VocalScaleDirection.DESCENDING

    from domain.vocal_training import VocalExerciseType

    view._start_exercise(VocalExerciseType.SCALE_SINGING)

    assert captured == {
        "exercise": VocalExerciseType.SCALE_SINGING,
        "scale_type": VocalScaleType.NATURAL_MINOR,
        "scale_length": VocalScaleLength.FIVE_NOTE,
        "scale_direction": VocalScaleDirection.DESCENDING,
    }
    assert view.target_text.value == "Target notes: C5 · A#4 · A4 · G4 · F4"


def test_non_scale_exercises_hide_scale_settings():
    view = make_view()
    view.scale_settings_row.visible = True
    view.controller.start_exercise = lambda exercise: SimpleNamespace(
        target_midi_notes=(69,)
    )

    from domain.vocal_training import VocalExerciseType

    view._start_exercise(VocalExerciseType.PITCH_MATCHING)

    assert view.scale_settings_row.visible is False
    assert view.target_text.value == "Target notes: A4"


def test_vocal_trainer_starts_at_freshman_level():
    view = make_view()
    assert view.selected_level == VocalistLevel.FRESHMAN
    assert view.unlocked_level == VocalistLevel.SENIOR


def test_vocal_trainer_displays_all_four_level_cards():
    view = make_view()
    assert len(view.level_selector.controls) == 4
    titles = [card.content.controls[0].value for card in view.level_selector.controls]
    assert titles == [
        "Freshman Vocalist",
        "Sophomore Vocalist",
        "Junior Vocalist",
        "Senior Vocalist",
    ]


def test_all_levels_are_available_during_student_testing():
    view = make_view()
    cards = view.level_selector.controls
    buttons = [card.content.controls[2] for card in cards]
    assert all(button.disabled is False for button in buttons)
    assert all(card.content.controls[1].value == "AVAILABLE" for card in cards)


def test_level_overview_is_centered_and_does_not_repeat_exercise_cards():
    view = make_view()

    assert isinstance(view.curriculum_content, ft.Container)
    assert isinstance(view.curriculum_content.content, ft.Column)
    overview = view.curriculum_content.content.controls

    assert overview[0].value == "Freshman Vocalist"
    assert overview[0].text_align == ft.TextAlign.CENTER
    assert overview[1].value == (
        "Develop pitch accuracy, vocal control, and musical flexibility."
    )
    assert overview[1].text_align == ft.TextAlign.CENTER
    assert overview[3].value == (
        f"Level assessment: {PASSING_SCORE:.0f}% overall required to advance."
    )
    assert overview[3].text_align == ft.TextAlign.CENTER
    assert len(overview) == 5


def test_freshman_workspace_exposes_each_required_exercise():
    view = make_view()
    assert set(view.exercise_buttons) == set(FRESHMAN_EXERCISES)
    assert set(view.exercise_score_labels) == set(FRESHMAN_EXERCISES)
    assert view.finish_button.disabled
    assert view.cancel_button.disabled


def test_exercise_controls_follow_playback_and_recording_states():
    view = make_view()

    view._set_exercise_controls(active=True, recording=False)
    assert all(button.disabled for button in view.exercise_buttons.values())
    assert view.finish_button.disabled
    assert view.cancel_button.disabled is False

    view._set_exercise_controls(active=True, recording=True)
    assert view.finish_button.disabled is False
    assert view.cancel_button.disabled is False

    view._set_exercise_controls(active=False, recording=False)
    assert all(not button.disabled for button in view.exercise_buttons.values())
    assert view.finish_button.disabled
    assert view.cancel_button.disabled


def test_senior_level_can_be_selected_during_student_testing():
    view = make_view()
    view._select_level(VocalistLevel.SENIOR)
    assert view.selected_level == VocalistLevel.SENIOR
    assert set(view.exercise_buttons) == set(
        get_curriculum(VocalistLevel.SENIOR).required_exercises
    )


def test_available_level_can_be_selected():
    view = make_view()
    view.unlocked_level = VocalistLevel.SOPHOMORE
    view._select_level(VocalistLevel.SOPHOMORE)
    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert view.curriculum_content.content.controls[0].value == "Sophomore Vocalist"
    assert view.exercise_workspace.visible is True
    assert set(view.exercise_buttons) == set(
        get_curriculum(VocalistLevel.SOPHOMORE).required_exercises
    )
    view._select_level(VocalistLevel.FRESHMAN)
    assert set(view.exercise_buttons) == set(FRESHMAN_EXERCISES)


def test_view_uses_the_progression_passing_threshold():
    view = make_view()
    assessment_text = view.curriculum_content.content.controls[3].value
    assert assessment_text == (
        f"Level assessment: {PASSING_SCORE:.0f}% overall required to advance."
    )


def test_vocal_trainer_restores_saved_progress_and_best_scores():
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 2, "unlocked_level": 3}
    app_state.db.best_scores = {next(iter(FRESHMAN_EXERCISES)): 87.5}

    view = make_view(app_state)

    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert view.unlocked_level == VocalistLevel.SENIOR
    assert view.controller.level == VocalistLevel.SOPHOMORE
    assert view.controller.unlocked_level == VocalistLevel.SENIOR
    exercise = next(iter(FRESHMAN_EXERCISES))
    assert view.controller.exercise_scores[(VocalistLevel.SOPHOMORE, exercise)] == 87.5
    assert view.exercise_score_labels[exercise].value == "Saved best 88%"
    assert view.exercise_workspace.visible is True


def test_on_enter_reloads_progress_for_the_current_active_player():
    app_state = FakeAppState()
    view = make_view(app_state)
    app_state.active_player_id = 2
    app_state.db.progress = {"current_level": 2, "unlocked_level": 2}
    app_state.db.best_scores = {next(iter(FRESHMAN_EXERCISES)): 92.0}

    view.on_enter()

    assert view.player_id == 2
    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert view.unlocked_level == VocalistLevel.SENIOR
    assert view.controller.level == VocalistLevel.SOPHOMORE
    exercise = next(iter(FRESHMAN_EXERCISES))
    assert view.controller.exercise_scores[(VocalistLevel.SOPHOMORE, exercise)] == 92.0


def test_selecting_level_loads_only_that_levels_best_scores():
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 1, "unlocked_level": 2}
    freshman_exercise = next(iter(FRESHMAN_EXERCISES))
    app_state.db.best_scores_by_level = {
        VocalistLevel.FRESHMAN: {freshman_exercise: 61.0},
        VocalistLevel.SOPHOMORE: {freshman_exercise: 94.0},
    }
    view = make_view(app_state)

    assert view.controller.exercise_scores == {
        (VocalistLevel.FRESHMAN, freshman_exercise): 61.0
    }
    view._select_level(VocalistLevel.SOPHOMORE)

    assert view.controller.exercise_scores == {
        (VocalistLevel.SOPHOMORE, freshman_exercise): 94.0
    }
    assert view.exercise_score_labels[freshman_exercise].value == "Saved best 94%"


def test_level_selection_is_blocked_during_an_active_exercise():
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 1, "unlocked_level": 2}
    view = make_view(app_state)
    view.controller.state = VocalExerciseState.RECORDING

    view._select_level(VocalistLevel.SOPHOMORE)

    assert view.selected_level == VocalistLevel.FRESHMAN
    assert view.controller.level == VocalistLevel.FRESHMAN
    assert view.controller.exercise_scores == {}
    assert app_state.db.saved_levels == []


def test_selecting_an_unlocked_level_saves_the_player_selection():
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 1, "unlocked_level": 2}
    view = make_view(app_state)

    view._select_level(VocalistLevel.SOPHOMORE)

    assert app_state.db.saved_levels == [(VocalistLevel.SOPHOMORE, 1)]
    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert view.controller.level == VocalistLevel.SOPHOMORE


def test_active_player_change_refreshes_progress_while_view_is_open():
    app_state = FakeAppState()
    view = make_view(app_state)
    exercise = next(iter(FRESHMAN_EXERCISES))

    app_state.active_player_id = 2
    app_state.db.progress = {"current_level": 2, "unlocked_level": 2}
    app_state.db.best_scores = {exercise: 91.5}
    app_state.notify_view_changed()

    assert view.player_id == 2
    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert view.unlocked_level == VocalistLevel.SENIOR
    assert view.controller.level == VocalistLevel.SOPHOMORE
    assert view.controller.exercise_scores == {
        (VocalistLevel.SOPHOMORE, exercise): 91.5
    }
    assert view.exercise_score_labels[exercise].value == "Saved best 92%"


def test_progress_reset_refreshes_scores_for_same_active_player():
    app_state = FakeAppState()
    exercise = next(iter(FRESHMAN_EXERCISES))
    app_state.db.progress = {"current_level": 2, "unlocked_level": 2}
    app_state.db.best_scores = {exercise: 88.0}
    view = make_view(app_state)

    assert view.controller.exercise_scores == {
        (VocalistLevel.SOPHOMORE, exercise): 88.0
    }

    app_state.db.progress = {"current_level": 1, "unlocked_level": 1}
    app_state.db.best_scores = {}
    app_state.notify_view_changed()

    assert view.player_id == 1
    assert view.selected_level == VocalistLevel.FRESHMAN
    assert view.unlocked_level == VocalistLevel.SENIOR
    assert view.controller.exercise_scores == {}
    assert view.exercise_score_labels[exercise].value == "Not completed"


def test_player_progress_refresh_waits_until_active_exercise_ends():
    app_state = FakeAppState()
    view = make_view(app_state)
    app_state.active_player_id = 2
    app_state.db.progress = {"current_level": 2, "unlocked_level": 2}
    app_state.db.best_scores = {}

    view.controller.state = VocalExerciseState.RECORDING
    app_state.notify_view_changed()

    assert view.player_id == 1
    assert view.controller.state == VocalExerciseState.RECORDING
    assert view._progress_refresh_pending is True

    view.controller.state = VocalExerciseState.CANCELLED
    view._handle_state_change(VocalExerciseState.CANCELLED)

    assert view.player_id == 2
    assert view.selected_level == VocalistLevel.SOPHOMORE
    assert view.controller.level == VocalistLevel.SOPHOMORE
    assert view._progress_refresh_pending is False


def test_finished_vocal_attempt_is_persisted_with_its_session_metadata():
    app_state = FakeAppState()
    view = make_view(app_state)
    exercise = FRESHMAN_EXERCISES[0]
    attempt = SimpleNamespace(
        level=VocalistLevel.FRESHMAN,
        target_midi_notes=(60,),
        target_duration_seconds=2.5,
        started_at=10.0,
        completed_at=13.0,
    )
    score = SimpleNamespace(
        exercise_type=exercise,
        overall_score=91.0,
        pitch_accuracy_score=92.0,
        duration_coverage_score=90.0,
        stability_score=91.0,
        voiced_frame_count=30,
        total_frame_count=32,
    )
    view.controller.last_attempt = attempt
    view.controller.finish_exercise = lambda: score
    view.controller.exercise_scores[(VocalistLevel.FRESHMAN, exercise)] = 91.0

    view._finish_exercise()

    assert app_state.db.saved_attempts == [
        {
            "level": VocalistLevel.FRESHMAN,
            "score": score,
            "target_midi_notes": (60,),
            "target_duration_seconds": 2.5,
            "started_at": 10.0,
            "completed_at": 13.0,
            "player_id": 1,
        }
    ]
    assert view.exercise_score_labels[exercise].value == "Saved best 91%"
    assert view.score_text.value.startswith("Saved score:")
    assert view.status_text.value.startswith("Exercise scored.")


def test_attempt_persistence_failure_keeps_the_score_and_reports_the_error():
    app_state = FakeAppState()
    view = make_view(app_state)
    exercise = FRESHMAN_EXERCISES[0]
    attempt = SimpleNamespace(
        level=VocalistLevel.FRESHMAN,
        target_midi_notes=(60,),
        target_duration_seconds=2.5,
        started_at=10.0,
        completed_at=13.0,
    )
    score = SimpleNamespace(
        exercise_type=exercise,
        overall_score=91.0,
        pitch_accuracy_score=92.0,
        duration_coverage_score=90.0,
        stability_score=91.0,
        voiced_frame_count=30,
        total_frame_count=32,
    )
    view.controller.last_attempt = attempt
    view.controller.finish_exercise = lambda: score
    view.controller.exercise_scores[(VocalistLevel.FRESHMAN, exercise)] = 91.0

    def fail_save(**kwargs):
        raise RuntimeError("database unavailable")

    app_state.db.record_vocal_exercise_attempt = fail_save
    view._finish_exercise()

    assert "could not be saved" in view.status_text.value
    assert view.score_text.value.startswith("Unsaved score:")
    assert view.exercise_score_labels[exercise].value == "Unsaved best 91%"


def test_vocal_assessment_is_persisted_for_the_active_player():
    app_state = FakeAppState()
    view = make_view(app_state)
    result = SimpleNamespace(
        passed=False,
        overall_score=75.0,
        missing_exercises=(FRESHMAN_EXERCISES[0],),
        unlocked_level=VocalistLevel.FRESHMAN,
    )
    view.controller.assess_level = lambda saved_scores: result

    view._assess_level()

    assert app_state.db.saved_assessments == [(result, 1)]
    assert "Not yet passed" in view.assessment_text.value


def test_assessment_persistence_failure_does_not_hide_the_assessment_result():
    app_state = FakeAppState()
    view = make_view(app_state)
    result = SimpleNamespace(
        passed=False,
        overall_score=75.0,
        missing_exercises=(FRESHMAN_EXERCISES[0],),
        unlocked_level=VocalistLevel.FRESHMAN,
    )
    view.controller.assess_level = lambda saved_scores: result

    def fail_save(result, player_id=None):
        raise RuntimeError("database unavailable")

    app_state.db.record_vocal_assessment = fail_save
    view._assess_level()

    assert "Not yet passed" in view.assessment_text.value
    assert "Assessment could not be saved" in view.assessment_text.value


def test_unsaved_attempt_is_visibly_distinguished_and_excluded_from_assessment(
    monkeypatch,
):
    monkeypatch.setattr(
        "ui.views.vocal_trainer_view.TESTING_ACCESS_ENABLED",
        False,
    )
    app_state = FakeAppState()
    view = make_view(app_state)
    exercise = FRESHMAN_EXERCISES[0]
    view.controller.exercise_scores[(VocalistLevel.FRESHMAN, exercise)] = 96.0
    view._refresh_exercise_scores()

    assert view.exercise_score_labels[exercise].value == "Unsaved best 96%"

    received = {}
    result = SimpleNamespace(
        passed=False,
        overall_score=0.0,
        missing_exercises=FRESHMAN_EXERCISES,
        unlocked_level=VocalistLevel.FRESHMAN,
    )

    def assess(saved_scores):
        received["scores"] = dict(saved_scores)
        return result

    view.controller.assess_level = assess
    view._assess_level()

    assert received["scores"] == {}
    assert view.unlocked_level == VocalistLevel.FRESHMAN


def test_assessment_message_uses_selected_sophomore_and_junior_progression(
    monkeypatch,
):
    monkeypatch.setattr(
        "ui.views.vocal_trainer_view.TESTING_ACCESS_ENABLED",
        False,
    )
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 2, "unlocked_level": 2}
    view = make_view(app_state)
    view._select_level(VocalistLevel.SOPHOMORE)
    result = SimpleNamespace(
        passed=True,
        overall_score=91.0,
        missing_exercises=(),
        unlocked_level=VocalistLevel.JUNIOR,
    )
    view.controller.assess_level = lambda saved_scores: result

    view._assess_level()

    assert view.status_text.value == "Sophomore Vocalist assessment passed."
    assert "Junior Vocalist progression is unlocked." in view.assessment_text.value
    assert view.unlocked_level == VocalistLevel.JUNIOR


def test_senior_assessment_message_does_not_claim_a_nonexistent_next_level(
    monkeypatch,
):
    monkeypatch.setattr(
        "ui.views.vocal_trainer_view.TESTING_ACCESS_ENABLED",
        False,
    )
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 4, "unlocked_level": 4}
    view = make_view(app_state)
    view._select_level(VocalistLevel.SENIOR)
    result = SimpleNamespace(
        passed=True,
        overall_score=94.0,
        missing_exercises=(),
        unlocked_level=VocalistLevel.SENIOR,
    )
    view.controller.assess_level = lambda saved_scores: result

    view._assess_level()

    assert view.status_text.value == "Senior Vocalist assessment passed."
    assert "Final curriculum level completed." in view.assessment_text.value


def test_assessment_save_failure_does_not_unlock_next_level():
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 1, "unlocked_level": 1}
    view = make_view(app_state)
    result = SimpleNamespace(
        passed=True,
        overall_score=90.0,
        missing_exercises=(),
        unlocked_level=VocalistLevel.SENIOR,
    )
    view.controller.assess_level = lambda saved_scores: result

    def fail_save(result, player_id=None):
        raise RuntimeError("database unavailable")

    app_state.db.record_vocal_assessment = fail_save
    view._assess_level()

    assert view.unlocked_level == VocalistLevel.SENIOR
    assert view.controller.unlocked_level == VocalistLevel.SENIOR
    assert "progression was not updated" in view.assessment_text.value
    assert "Assessment could not be saved" in view.assessment_text.value


def test_locked_level_stays_unavailable_when_testing_access_is_disabled(monkeypatch):
    monkeypatch.setattr(
        "ui.views.vocal_trainer_view.TESTING_ACCESS_ENABLED",
        False,
    )
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 1, "unlocked_level": 1}
    view = make_view(app_state)

    sophomore_card = view.level_selector.controls[int(VocalistLevel.SOPHOMORE) - 1]
    sophomore_button = sophomore_card.content.controls[2]

    assert view.unlocked_level == VocalistLevel.FRESHMAN
    assert sophomore_button.disabled is True
    assert sophomore_card.content.controls[1].value == "LOCKED"

    view._select_level(VocalistLevel.SOPHOMORE)

    assert view.selected_level == VocalistLevel.FRESHMAN


def test_failed_assessment_persistence_does_not_change_production_unlock(monkeypatch):
    monkeypatch.setattr(
        "ui.views.vocal_trainer_view.TESTING_ACCESS_ENABLED",
        False,
    )
    app_state = FakeAppState()
    app_state.db.progress = {"current_level": 1, "unlocked_level": 1}
    view = make_view(app_state)
    result = SimpleNamespace(
        passed=True,
        overall_score=90.0,
        missing_exercises=(),
        unlocked_level=VocalistLevel.SOPHOMORE,
    )
    view.controller.assess_level = lambda saved_scores: result

    def fail_save(result, player_id=None):
        raise RuntimeError("database unavailable")

    app_state.db.record_vocal_assessment = fail_save
    view._assess_level()

    assert view.unlocked_level == VocalistLevel.FRESHMAN
    assert view.controller.unlocked_level == VocalistLevel.FRESHMAN
    assert (
        "Sophomore Vocalist progression was not updated" in view.assessment_text.value
    )


def test_navigation_away_cancels_active_vocal_exercise(monkeypatch):
    view = make_view()
    cancelled = []
    view.controller.state = VocalExerciseState.RECORDING
    view.controller.cancel_exercise = lambda: cancelled.append(True)

    view.on_exit()

    assert cancelled == [True]


def test_saved_score_refresh_does_not_promote_a_higher_unsaved_score():
    app_state = FakeAppState()
    view = make_view(app_state)
    exercise = FRESHMAN_EXERCISES[0]
    view.controller.exercise_scores[(VocalistLevel.FRESHMAN, exercise)] = 98.0
    attempt = SimpleNamespace(
        level=VocalistLevel.FRESHMAN,
        target_midi_notes=(60,),
        target_duration_seconds=2.0,
        started_at=10.0,
        completed_at=12.0,
    )
    saved_score = SimpleNamespace(
        exercise_type=exercise,
        overall_score=75.0,
        pitch_accuracy_score=75.0,
        duration_coverage_score=75.0,
        stability_score=75.0,
        completion_score=100.0,
        note_scores=(75.0,),
        voiced_frame_count=20,
        total_frame_count=22,
    )
    view.controller.last_attempt = attempt
    view.controller.finish_exercise = lambda: saved_score

    view._finish_exercise()

    assert app_state.db.get_vocal_best_scores(VocalistLevel.FRESHMAN)[exercise] == 75.0
    assert view._saved_exercise_scores[exercise] == 75.0
    assert view.exercise_score_labels[exercise].value == "Unsaved best 98%"
