# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Test Vocal Trainer reference generation and shared playback routing."""

import random

import pytest

from core.vocal_reference_player import VocalReferencePlayer
from domain.vocal_reference import (
    VocalRange,
    VocalRangePreset,
    VocalReference,
    VocalReferenceGenerator,
    VocalScaleDirection,
    VocalScaleLength,
    VocalScaleType,
    vocal_range_for_preset,
)
from domain.vocal_training import VocalExerciseType
from dsp.sample_player import SamplePlayer


class FakeSamplePlayer:
    def __init__(self):
        self.calls = []

    def play_midi_note(self, midi_number, **kwargs):
        self.calls.append(("note", midi_number, kwargs))

    def play_midi_sequence(self, midi_numbers, **kwargs):
        self.calls.append(("sequence", midi_numbers, kwargs))


class FixedIntervalRandom(random.Random):
    def choice(self, sequence):
        if sequence == (2, 3, 4, 5, 7, 8, 9, 12):
            return 12
        return super().choice(sequence)


def test_default_range_is_configurable_and_not_a_voice_type():
    generator = VocalReferenceGenerator(VocalRange(52, 79))

    reference = generator.generate(
        VocalExerciseType.PITCH_MATCHING,
        root_midi=60,
    )

    assert reference.target_midi_notes == (60,)
    assert generator.vocal_range == VocalRange(52, 79)


def test_voice_presets_use_conservative_beginner_ranges():
    assert vocal_range_for_preset(VocalRangePreset.MALE) == VocalRange(48, 67)
    assert vocal_range_for_preset(VocalRangePreset.FEMALE) == VocalRange(55, 74)


def test_sustained_note_beginner_target_duration_is_two_seconds():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE,
        root_midi=60,
    )

    assert reference.target_duration_seconds == 2.0


def test_pitch_matching_generates_one_note_with_default_timing():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING,
        root_midi=69,
    )

    assert reference.target_midi_notes == (69,)
    assert reference.note_duration_seconds == 0.9
    assert reference.target_duration_seconds == 1.5
    assert reference.to_session_plan().target_midi_notes == (69,)


def test_scale_session_plan_preserves_reference_timing():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60,
    )

    plan = reference.to_session_plan()

    assert plan.note_duration_seconds == reference.note_duration_seconds
    assert plan.gap_seconds == reference.gap_seconds
    assert plan.target_midi_notes == reference.target_midi_notes


def test_multi_note_reference_preserves_timing_in_session_plan():
    reference = VocalReferenceGenerator(rng=random.Random(9)).generate(
        VocalExerciseType.INTERVAL_SINGING,
        root_midi=60,
    )

    plan = reference.to_session_plan()

    assert len(plan.target_midi_notes) == 2
    assert plan.note_duration_seconds == reference.note_duration_seconds
    assert plan.gap_seconds == reference.gap_seconds


def test_sustained_note_uses_longer_vocal_target_duration():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE,
        root_midi=60,
    )

    assert reference.target_midi_notes == (60,)
    assert reference.note_duration_seconds == 1.2
    assert reference.target_duration_seconds == 4.0


@pytest.mark.parametrize(
    ("scale_type", "scale_length", "direction", "expected"),
    [
        (
            VocalScaleType.MAJOR,
            VocalScaleLength.FIVE_NOTE,
            VocalScaleDirection.ASCENDING,
            (60, 62, 64, 65, 67),
        ),
        (
            VocalScaleType.NATURAL_MINOR,
            VocalScaleLength.FIVE_NOTE,
            VocalScaleDirection.DESCENDING,
            (72, 70, 69, 67, 65),
        ),
        (
            VocalScaleType.MAJOR,
            VocalScaleLength.FULL_OCTAVE,
            VocalScaleDirection.ASCENDING,
            (60, 62, 64, 65, 67, 69, 71, 72),
        ),
        (
            VocalScaleType.NATURAL_MINOR,
            VocalScaleLength.FULL_OCTAVE,
            VocalScaleDirection.DESCENDING,
            (72, 70, 69, 67, 65, 64, 62, 60),
        ),
    ],
)
def test_scale_generation_supports_size_and_direction(
    scale_type, scale_length, direction, expected
):
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60 if direction == VocalScaleDirection.ASCENDING else 72,
        scale_type=scale_type,
        scale_length=scale_length,
        scale_direction=direction,
    )

    assert reference.target_midi_notes == expected
    assert reference.scale_type == scale_type
    assert reference.scale_length == scale_length
    assert reference.scale_direction == direction


def test_scale_defaults_to_five_note_ascending_major():
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60,
    )

    assert reference.target_midi_notes == (60, 62, 64, 65, 67)
    assert reference.scale_type == VocalScaleType.MAJOR
    assert reference.scale_length == VocalScaleLength.FIVE_NOTE
    assert reference.scale_direction == VocalScaleDirection.ASCENDING


def test_scale_ascending_root_respects_selected_scale_boundary():
    generator = VocalReferenceGenerator(VocalRange(48, 72))

    with pytest.raises(ValueError, match="Root note"):
        generator.generate(
            VocalExerciseType.SCALE_SINGING,
            root_midi=66,
            scale_length=VocalScaleLength.FIVE_NOTE,
        )


def test_scale_descending_root_respects_selected_scale_boundary():
    generator = VocalReferenceGenerator(VocalRange(48, 72))

    with pytest.raises(ValueError, match="Root note"):
        generator.generate(
            VocalExerciseType.SCALE_SINGING,
            root_midi=54,
            scale_length=VocalScaleLength.FULL_OCTAVE,
            scale_direction=VocalScaleDirection.DESCENDING,
        )


def test_scale_range_only_needs_selected_pattern_span():
    reference = VocalReferenceGenerator(VocalRange(60, 67)).generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60,
        scale_length=VocalScaleLength.FIVE_NOTE,
    )

    assert reference.target_midi_notes == (60, 62, 64, 65, 67)


def test_scale_reference_rejects_wrong_note_count():
    with pytest.raises(ValueError, match="exactly 5"):
        VocalReference(
            exercise_type=VocalExerciseType.SCALE_SINGING,
            target_midi_notes=(60, 62, 64, 65, 67, 69),
            target_duration_seconds=3.0,
            note_duration_seconds=0.5,
            scale_type=VocalScaleType.MAJOR,
            scale_length=VocalScaleLength.FIVE_NOTE,
            scale_direction=VocalScaleDirection.ASCENDING,
        )


def test_random_generation_can_be_reproduced_with_seeded_rng():
    first = VocalReferenceGenerator(rng=random.Random(17))
    second = VocalReferenceGenerator(rng=random.Random(17))

    assert first.generate(VocalExerciseType.PITCH_MATCHING) == second.generate(
        VocalExerciseType.PITCH_MATCHING
    )


def test_scale_root_is_limited_to_one_octave_below_range_ceiling():
    generator = VocalReferenceGenerator(VocalRange(48, 72))

    with pytest.raises(ValueError, match="Root note"):
        generator.generate(
            VocalExerciseType.SCALE_SINGING,
            root_midi=61,
            scale_length=VocalScaleLength.FULL_OCTAVE,
        )


def test_scale_requires_at_least_one_octave_of_range():
    generator = VocalReferenceGenerator(VocalRange(60, 71))

    with pytest.raises(ValueError, match="too narrow"):
        generator.generate(
            VocalExerciseType.SCALE_SINGING,
            scale_length=VocalScaleLength.FULL_OCTAVE,
        )


@pytest.mark.parametrize("root", [47, 85, -1, 109])
def test_rejects_roots_outside_configured_or_supported_range(root):
    with pytest.raises(ValueError, match="Root note"):
        VocalReferenceGenerator().generate(
            VocalExerciseType.PITCH_MATCHING,
            root_midi=root,
        )


def test_rejects_invalid_root_type():
    with pytest.raises(TypeError, match="integer MIDI"):
        VocalReferenceGenerator().generate(
            VocalExerciseType.PITCH_MATCHING,
            root_midi=60.5,
        )


def test_interval_generation_rejects_ranges_that_cannot_fit_selected_interval():
    generator = VocalReferenceGenerator(
        VocalRange(60, 70),
        rng=FixedIntervalRandom(23),
    )

    with pytest.raises(ValueError, match="too narrow for the selected interval"):
        generator.generate(VocalExerciseType.INTERVAL_SINGING, root_midi=65)


def test_interval_generation_chooses_the_only_valid_direction():
    generator = VocalReferenceGenerator(
        VocalRange(60, 72),
        rng=FixedIntervalRandom(23),
    )

    reference = generator.generate(
        VocalExerciseType.INTERVAL_SINGING,
        root_midi=60,
    )

    assert reference.target_midi_notes == (60, 72)


@pytest.mark.parametrize(
    "exercise_type",
    [
        VocalExerciseType.INTERVAL_SINGING,
        VocalExerciseType.ARPEGGIO_SINGING,
        VocalExerciseType.PITCH_SLIDES,
        VocalExerciseType.CHROMATIC_SCALES,
        VocalExerciseType.MELODIC_REPRODUCTION,
        VocalExerciseType.VIBRATO_CONTROL,
        VocalExerciseType.REGISTER_TRANSITIONS,
        VocalExerciseType.ADVANCED_MELODIC_REPRODUCTION,
        VocalExerciseType.EXTENDED_ARPEGGIOS,
        VocalExerciseType.EXPRESSIVE_PITCH_CONTROL,
    ],
)
def test_generates_reference_for_every_upper_level_exercise(exercise_type):
    reference = VocalReferenceGenerator(rng=random.Random(23)).generate(
        exercise_type, root_midi=60
    )

    assert reference.exercise_type == exercise_type
    assert len(reference.target_midi_notes) >= 1
    assert all(48 <= note <= 84 for note in reference.target_midi_notes)
    assert reference.target_duration_seconds > 0
    assert reference.note_duration_seconds > 0


def test_rejects_invalid_scale_type():
    with pytest.raises(TypeError, match="VocalScaleType"):
        VocalReferenceGenerator().generate(
            VocalExerciseType.SCALE_SINGING,
            scale_type="major",
        )


def test_rejects_invalid_range():
    with pytest.raises(ValueError, match="within MIDI"):
        VocalRange(10, 84)


def test_rejects_reversed_range():
    with pytest.raises(ValueError, match="within MIDI"):
        VocalRange(84, 48)


def test_rejects_non_integer_range_limits():
    with pytest.raises(TypeError, match="integer MIDI"):
        VocalRange(48.0, 84)


def test_reference_validates_duration_values():
    with pytest.raises(ValueError, match="target duration"):
        VocalReference(
            VocalExerciseType.PITCH_MATCHING,
            (60,),
            float("nan"),
            1.0,
        )


def test_reference_player_uses_single_note_playback_for_pitch_matching():
    player = FakeSamplePlayer()
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.PITCH_MATCHING,
        root_midi=64,
    )

    def completed():
        return None

    VocalReferencePlayer(player).play(reference, on_complete=completed)

    assert player.calls[0][0:2] == ("note", 64)
    assert player.calls[0][2]["duration_sec"] == 0.9
    assert player.calls[0][2]["on_complete"] is completed


def test_reference_player_uses_single_note_playback_for_sustained_note():
    player = FakeSamplePlayer()
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SUSTAINED_NOTE,
        root_midi=64,
    )

    VocalReferencePlayer(player).play(reference)

    assert player.calls[0][0:2] == ("note", 64)
    assert player.calls[0][2]["duration_sec"] == 1.2


def test_reference_player_uses_sequence_playback_for_scales():
    player = FakeSamplePlayer()
    reference = VocalReferenceGenerator().generate(
        VocalExerciseType.SCALE_SINGING,
        root_midi=60,
    )

    VocalReferencePlayer(player).play(reference)

    assert player.calls[0][0] == "sequence"
    assert player.calls[0][1] == list(reference.target_midi_notes)
    assert player.calls[0][2]["note_duration_sec"] == 0.55
    assert player.calls[0][2]["gap_sec"] == 0.12


def test_reference_player_rejects_non_reference_input():
    with pytest.raises(TypeError, match="VocalReference"):
        VocalReferencePlayer(FakeSamplePlayer()).play(object())


def test_player_defaults_to_shared_sample_player(monkeypatch):
    shared = FakeSamplePlayer()
    monkeypatch.setattr(
        SamplePlayer,
        "get_shared_instance",
        classmethod(lambda cls: shared),
    )

    assert VocalReferencePlayer().sample_player is shared


def test_two_pitch_matching_generates_two_nearby_notes():
    reference = VocalReferenceGenerator(rng=random.Random(23)).generate(
        VocalExerciseType.TWO_PITCH_MATCHING,
        root_midi=60,
    )
    assert len(reference.target_midi_notes) == 2
    assert (
        2 <= abs(reference.target_midi_notes[1] - reference.target_midi_notes[0]) <= 5
    )
    assert reference.note_duration_seconds == 1.0
    assert reference.gap_seconds == 0.35


def test_two_pitch_matching_rejects_reference_with_wrong_note_count():
    with pytest.raises(ValueError, match="exactly two"):
        VocalReference(
            VocalExerciseType.TWO_PITCH_MATCHING,
            (60,),
            1.0,
            1.0,
        )
