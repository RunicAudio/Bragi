# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test independent Vocal Trainer exercise scoring."""

import pytest

from domain.vocal_reference import VocalReferenceGenerator, VocalScaleType
from domain.vocal_session import VocalExerciseAttempt
from domain.vocal_scoring import score_vocal_attempt
from domain.vocal_training import VocalExerciseType, VocalistLevel
from domain.vocal_analysis_data import VocalPitchAnalysis


def analysis(
    midi: int,
    cents: float = 0.0,
    *,
    voiced: bool = True,
    stability: float = 8.0,
):
    return VocalPitchAnalysis(
        midi_number=midi if voiced else -1,
        cents_deviation=cents,
        is_voiced=voiced,
        pitch_stability_cents=stability,
    )


def attempt(
    reference,
    analyses,
    timestamps,
    *,
    started=10.0,
    level=VocalistLevel.FRESHMAN,
):
    return VocalExerciseAttempt(
        level=level,
        exercise_type=reference.exercise_type,
        target_midi_notes=reference.target_midi_notes,
        target_duration_seconds=reference.target_duration_seconds,
        started_at=started,
        completed_at=timestamps[-1] if timestamps else started,
        analyses=tuple(analyses),
        analysis_timestamps=tuple(timestamps),
        note_duration_seconds=(
            reference.note_duration_seconds
            if len(reference.target_midi_notes) > 1
            else None
        ),
        gap_seconds=(
            reference.gap_seconds if len(reference.target_midi_notes) > 1 else 0.0
        ),
    )


def test_pitch_matching_scores_exact_target_at_one_hundred_percent():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING, root_midi=69
    )
    result = score_vocal_attempt(
        attempt(
            reference,
            [analysis(69) for _ in range(5)],
            [10.0 + i * 0.1 for i in range(5)],
        ),
        reference,
    )
    assert result.overall_score == 100.0
    assert result.pitch_accuracy_score == 100.0
    assert result.completion_score == 100.0


def test_pitch_matching_grades_error_outside_tolerance_continuously():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING, root_midi=69
    )
    result = score_vocal_attempt(
        attempt(
            reference,
            [analysis(70) for _ in range(4)],
            [10.0, 10.1, 10.2, 10.3],
        ),
        reference,
        cents_tolerance=50,
    )
    assert result.overall_score == 0.0


def test_unvoiced_attempt_receives_zero_pitch_score():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING, root_midi=69
    )
    result = score_vocal_attempt(
        attempt(reference, [analysis(69, voiced=False)], [10.1]),
        reference,
    )
    assert result.overall_score == 0.0
    assert result.voiced_frame_count == 0


def test_sustained_note_combines_pitch_duration_and_stability():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE, root_midi=60
    )
    timestamps = [10.0 + index * 0.1 for index in range(40)]
    result = score_vocal_attempt(
        attempt(reference, [analysis(60) for _ in timestamps], timestamps),
        reference,
    )
    assert result.pitch_accuracy_score == 100.0
    assert result.duration_coverage_score == 100.0
    assert result.stability_score == 100.0
    assert result.overall_score == 100.0


def test_two_second_c4_sustained_note_can_receive_full_score():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE,
        root_midi=60,
    )
    timestamps = [10.0 + index * 0.1 for index in range(21)]
    analyses = [analysis(60) for _ in timestamps]

    result = score_vocal_attempt(
        attempt(reference, analyses, timestamps),
        reference,
    )

    assert reference.target_duration_seconds == 2.0
    assert result.pitch_accuracy_score == 100.0
    assert result.duration_coverage_score == 100.0
    assert result.overall_score == 100.0


def test_zero_residual_stability_is_scored_as_stable():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE, root_midi=60
    )
    timestamps = [10.0 + index * 0.1 for index in range(40)]
    analyses = [analysis(60, stability=0.0) for _ in timestamps]
    result = score_vocal_attempt(attempt(reference, analyses, timestamps), reference)
    assert result.stability_score == 100.0


def test_sustained_note_natural_vibrato_is_not_penalized_when_residual_is_stable():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE, root_midi=60
    )
    timestamps = [10.0 + index * 0.1 for index in range(40)]
    analyses = [
        VocalPitchAnalysis(
            midi_number=60,
            is_voiced=True,
            pitch_stability_cents=7.0,
            vibrato_rate_hz=5.2,
            vibrato_extent_cents=28.0,
        )
        for _ in timestamps
    ]
    result = score_vocal_attempt(attempt(reference, analyses, timestamps), reference)
    assert result.stability_score == 100.0


def test_interval_scoring_assigns_frames_to_both_timed_note_windows():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.INTERVAL_SINGING,
        root_midi=60,
    )
    cycle = reference.note_duration_seconds + reference.gap_seconds
    timestamps = [10.1, 10.0 + cycle + 0.1]
    analyses = [analysis(note) for note in reference.target_midi_notes]

    result = score_vocal_attempt(attempt(reference, analyses, timestamps), reference)

    assert result.overall_score == 100.0
    assert result.completion_score == 100.0
    assert result.note_scores == (100.0, 100.0)


def test_scale_scoring_assigns_frames_to_their_timed_note_windows():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60,
        scale_type=VocalScaleType.MAJOR,
    )
    timestamps = []
    analyses = []
    cycle = reference.note_duration_seconds + reference.gap_seconds
    for index, target in enumerate(reference.target_midi_notes):
        for offset in (0.1, 0.25, 0.4):
            timestamps.append(10.0 + index * cycle + offset)
            analyses.append(analysis(target))
    result = score_vocal_attempt(attempt(reference, analyses, timestamps), reference)
    assert result.overall_score == 100.0
    assert result.completion_score == 100.0
    assert result.note_scores == (100.0,) * len(reference.target_midi_notes)


def test_scale_missing_note_reduces_completion_and_total_score():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING, root_midi=60
    )
    timestamps = []
    analyses = []
    cycle = reference.note_duration_seconds + reference.gap_seconds
    for index, target in enumerate(reference.target_midi_notes):
        if index == 2:
            continue
        timestamps.append(10.0 + index * cycle + 0.2)
        analyses.append(analysis(target))
    result = score_vocal_attempt(attempt(reference, analyses, timestamps), reference)
    assert result.completion_score == pytest.approx(100 * 4 / 5, abs=0.01)
    assert result.overall_score == pytest.approx(100 * 4 / 5, abs=0.01)


def test_scale_wrong_note_is_scored_against_only_its_own_slot():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING, root_midi=60
    )
    timestamps = [
        10.0 + index * (reference.note_duration_seconds + reference.gap_seconds) + 0.2
        for index in range(len(reference.target_midi_notes))
    ]
    analyses = [analysis(note) for note in reference.target_midi_notes]
    analyses[3] = analysis(reference.target_midi_notes[3] + 1)
    result = score_vocal_attempt(attempt(reference, analyses, timestamps), reference)
    assert result.note_scores[3] == 0.0
    assert result.overall_score < 100.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cents_tolerance": 0},
        {"cents_tolerance": float("nan")},
        {"cents_tolerance": True},
    ],
)
def test_rejects_invalid_tolerance(kwargs):
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING, root_midi=69
    )
    current = attempt(reference, [analysis(69)], [10.1])
    with pytest.raises(ValueError, match="cents_tolerance"):
        score_vocal_attempt(current, reference, **kwargs)


def test_rejects_mismatched_reference_targets():
    generator = VocalReferenceGenerator()
    reference = generator.generate(VocalExerciseType.PITCH_MATCHING, root_midi=69)
    other = generator.generate(VocalExerciseType.PITCH_MATCHING, root_midi=70)
    current = attempt(reference, [analysis(69)], [10.1])
    with pytest.raises(ValueError, match="targets must match"):
        score_vocal_attempt(current, other)


def test_rejects_attempt_timestamp_alignment_errors():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING, root_midi=69
    )
    current = attempt(reference, [analysis(69)], [10.1])
    malformed = VocalExerciseAttempt(
        level=current.level,
        exercise_type=current.exercise_type,
        target_midi_notes=current.target_midi_notes,
        target_duration_seconds=current.target_duration_seconds,
        started_at=current.started_at,
        completed_at=current.completed_at,
        analyses=current.analyses,
        analysis_timestamps=(),
    )
    with pytest.raises(ValueError, match="equal lengths"):
        score_vocal_attempt(malformed, reference)


def test_sustained_note_duration_uses_voiced_capture_intervals_and_gaps():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE, root_midi=60
    )
    timestamps = [10.0 + index * 0.1 for index in range(40)]
    analyses = [analysis(60, voiced=index % 2 == 0) for index in range(40)]

    result = score_vocal_attempt(
        attempt(reference, analyses, timestamps),
        reference,
    )

    assert result.duration_coverage_score == pytest.approx(50.0, abs=0.01)



@pytest.mark.parametrize("cents", [-60.0, 60.0])
def test_pitch_matching_scores_consistent_small_pitch_error_continuously(cents):
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING,
        root_midi=69,
    )
    timestamps = [10.0 + offset for offset in (0.05, 0.14, 0.27, 0.39, 0.48)]
    analyses = [analysis(69, cents=cents) for _ in timestamps]

    result = score_vocal_attempt(
        attempt(reference, analyses, timestamps),
        reference,
        cents_tolerance=50.0,
    )

    assert result.pitch_accuracy_score == pytest.approx(80.0)
    assert result.overall_score == pytest.approx(80.0)


def test_sustained_note_does_not_credit_a_long_gap_as_voiced_duration():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE,
        root_midi=60,
    )
    current = attempt(
        reference,
        [analysis(60), analysis(60, voiced=False)],
        [10.0, 11.5],
    )

    result = score_vocal_attempt(current, reference)

    assert result.duration_coverage_score <= 12.5
    assert result.overall_score < 80.0


def test_scale_scoring_tolerates_small_timing_variations_inside_note_windows():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60,
    )
    cycle = reference.note_duration_seconds + reference.gap_seconds
    offsets = (0.08, 0.22, 0.46)
    timestamps = []
    analyses = []
    for index, target in enumerate(reference.target_midi_notes):
        for offset in offsets:
            timestamps.append(10.0 + index * cycle + offset)
            analyses.append(analysis(target, cents=20.0))

    result = score_vocal_attempt(
        attempt(reference, analyses, timestamps),
        reference,
    )

    assert result.completion_score == 100.0
    assert result.overall_score == 100.0
