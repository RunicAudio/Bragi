# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Score vocal exercise attempts against their generated references."""

from dataclasses import dataclass
import math
from statistics import median

from domain.vocal_reference import VocalReference
from domain.vocal_session import VocalExerciseAttempt
from domain.vocal_training import VocalExerciseType


@dataclass(frozen=True)
class VocalExerciseScore:
    """Transparent exercise score; it does not decide academic progression."""

    exercise_type: VocalExerciseType
    overall_score: float
    pitch_accuracy_score: float
    duration_coverage_score: float
    stability_score: float
    completion_score: float
    note_scores: tuple[float, ...]
    voiced_frame_count: int
    total_frame_count: int


def score_vocal_attempt(
    attempt: VocalExerciseAttempt,
    reference: VocalReference,
    cents_tolerance: float = 50.0,
) -> VocalExerciseScore:
    """Score a completed attempt against the exact reference that generated it.

    Pitch accuracy is graded continuously: zero cents error and errors within
    the configured tolerance earn 100; errors at or beyond twice the tolerance
    earn zero. Scale frames are assigned to timed note windows.

    Sustained-note coverage integrates voiced capture intervals using their
    actual timestamps. Stability uses the analyzer's detrended residual, which
    removes detected natural vibrato before measuring residual pitch movement.
    """
    if not isinstance(attempt, VocalExerciseAttempt):
        raise TypeError("attempt must be a VocalExerciseAttempt")
    if not isinstance(reference, VocalReference):
        raise TypeError("reference must be a VocalReference")
    if attempt.exercise_type != reference.exercise_type:
        raise ValueError("Attempt and reference exercise types must match.")
    if attempt.target_midi_notes != reference.target_midi_notes:
        raise ValueError("Attempt targets must match the generated reference.")
    if attempt.target_duration_seconds != reference.target_duration_seconds:
        raise ValueError("Attempt duration must match the generated reference.")
    if (
        isinstance(cents_tolerance, bool)
        or not isinstance(cents_tolerance, (int, float))
        or not math.isfinite(cents_tolerance)
        or cents_tolerance <= 0
    ):
        raise ValueError("cents_tolerance must be a finite positive number.")
    if len(attempt.analyses) != len(attempt.analysis_timestamps):
        raise ValueError("Attempt analyses and timestamps must have equal lengths.")
    if any(not math.isfinite(timestamp) for timestamp in attempt.analysis_timestamps):
        raise ValueError("Attempt timestamps must be finite.")
    if any(
        later < earlier
        for earlier, later in zip(
            attempt.analysis_timestamps, attempt.analysis_timestamps[1:]
        )
    ):
        raise ValueError("Attempt timestamps must be chronological.")

    voiced = [
        (analysis, timestamp)
        for analysis, timestamp in zip(attempt.analyses, attempt.analysis_timestamps)
        if analysis.is_voiced and analysis.midi_number >= 0
    ]
    voiced_count = len(voiced)
    total_count = len(attempt.analyses)

    def accuracy_for(analysis, target_note: int) -> float:
        error_cents = abs(
            (analysis.midi_number - target_note) * 100.0 + analysis.cents_deviation
        )
        excess_error = max(0.0, error_cents - cents_tolerance)
        return max(0.0, 100.0 * (1.0 - excess_error / cents_tolerance))

    note_scores: tuple[float, ...]
    duration_coverage = 0.0
    stability_score = 0.0

    if len(reference.target_midi_notes) > 1:
        if attempt.note_duration_seconds is None:
            raise ValueError("Multi-note attempt is missing note timing information.")
        if (
            attempt.note_duration_seconds != reference.note_duration_seconds
            or attempt.gap_seconds != reference.gap_seconds
        ):
            raise ValueError("Attempt timing must match its reference.")
        slots: list[list[float]] = [[] for _ in reference.target_midi_notes]
        cycle = reference.note_duration_seconds + reference.gap_seconds
        for analysis, timestamp in voiced:
            elapsed = timestamp - attempt.started_at
            if elapsed < 0:
                continue
            note_index = int(elapsed // cycle)
            if note_index >= len(slots):
                continue
            note_offset = elapsed - note_index * cycle
            if note_offset < reference.note_duration_seconds:
                slots[note_index].append(
                    accuracy_for(analysis, reference.target_midi_notes[note_index])
                )
        note_scores = tuple(
            sum(values) / len(values) if values else 0.0 for values in slots
        )
        completion_score = 100.0 * sum(bool(values) for values in slots) / len(slots)
        pitch_accuracy = sum(note_scores) / len(note_scores)
        overall = pitch_accuracy
    else:
        note_scores = (
            sum(
                accuracy_for(analysis, reference.target_midi_notes[0])
                for analysis, _ in voiced
            )
            / voiced_count
            if voiced_count
            else 0.0,
        )
        pitch_accuracy = note_scores[0]
        completion_score = 100.0 if voiced_count else 0.0

        if attempt.exercise_type == VocalExerciseType.SUSTAINED_NOTE:
            intervals = [
                later - earlier
                for earlier, later in zip(
                    attempt.analysis_timestamps, attempt.analysis_timestamps[1:]
                )
                if later > earlier
            ]
            final_frame_interval = min(median(intervals), 0.25) if intervals else 0.0
            estimated_voiced_seconds = 0.0
            for index, (analysis, timestamp) in enumerate(
                zip(attempt.analyses, attempt.analysis_timestamps)
            ):
                if not analysis.is_voiced or analysis.midi_number < 0:
                    continue
                if index + 1 < total_count:
                    next_timestamp = attempt.analysis_timestamps[index + 1]
                    frame_end = min(
                        next_timestamp,
                        timestamp + final_frame_interval,
                    )
                else:
                    frame_end = timestamp + final_frame_interval
                frame_start = max(timestamp, attempt.started_at)
                frame_end = min(
                    frame_end,
                    attempt.started_at + attempt.target_duration_seconds,
                )
                estimated_voiced_seconds += max(0.0, frame_end - frame_start)
            estimated_voiced_seconds = min(
                attempt.target_duration_seconds,
                estimated_voiced_seconds,
            )
            duration_coverage = (
                100.0 * estimated_voiced_seconds / attempt.target_duration_seconds
            )
            stability_score = _stability_score(attempt)
            overall = (
                0.70 * pitch_accuracy
                + 0.20 * duration_coverage
                + 0.10 * stability_score
            )
        else:
            overall = pitch_accuracy

    return VocalExerciseScore(
        exercise_type=attempt.exercise_type,
        overall_score=round(max(0.0, min(100.0, overall)), 2),
        pitch_accuracy_score=round(pitch_accuracy, 2),
        duration_coverage_score=round(duration_coverage, 2),
        stability_score=round(stability_score, 2),
        completion_score=round(completion_score, 2),
        note_scores=tuple(round(score, 2) for score in note_scores),
        voiced_frame_count=voiced_count,
        total_frame_count=total_count,
    )


def _stability_score(attempt: VocalExerciseAttempt) -> float:
    """Convert the final vibrato-aware residual stability measurement to 0–100."""
    voiced_stability = [
        analysis.pitch_stability_cents
        for analysis in attempt.analyses
        if analysis.is_voiced and analysis.midi_number >= 0
    ]
    # The analyzer needs at least 12 voiced frames before this measurement is valid.
    if len(voiced_stability) < 12:
        return 0.0
    residual_cents = median(voiced_stability[-5:])
    return max(
        0.0,
        min(100.0, 100.0 * (1.0 - max(0.0, residual_cents - 10.0) / 50.0)),
    )
