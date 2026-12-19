# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
import pytest

from domain.music_theory import CHROMATIC_SHARPS
from domain.scale_definitions import (
    SCALE_FORMULAS,
    ScaleType,
    ScaleDefinition,
)

# ============================================================
# SCALE FORMULAS
# ============================================================

class TestScaleFormulas:

    def test_all_four_scale_types_are_defined(self):
        assert len(SCALE_FORMULAS) == 4
        assert set(SCALE_FORMULAS) == set(ScaleType)

    @pytest.mark.parametrize(
        "scale_type, expected",
        [
            (ScaleType.MAJOR, [0, 2, 4, 5, 7, 9, 11]),
            (ScaleType.NATURAL_MINOR, [0, 2, 3, 5, 7, 8, 10]),
            (ScaleType.MAJOR_PENTATONIC, [0, 2, 4, 7, 9]),
            (ScaleType.MINOR_PENTATONIC, [0, 3, 5, 7, 10]),
        ],
    )
    def test_scale_formula_intervals(self, scale_type, expected):
        assert SCALE_FORMULAS[scale_type] == expected

    def test_major_scale_has_seven_notes(self):
        assert len(SCALE_FORMULAS[ScaleType.MAJOR]) == 7

    def test_natural_minor_scale_has_seven_notes(self):
        assert len(SCALE_FORMULAS[ScaleType.NATURAL_MINOR]) == 7

    def test_pentatonic_scales_have_five_notes(self):
        assert len(SCALE_FORMULAS[ScaleType.MAJOR_PENTATONIC]) == 5
        assert len(SCALE_FORMULAS[ScaleType.MINOR_PENTATONIC]) == 5

# ============================================================
# SCALE DEFINITIONS
# ============================================================

class TestScaleDefinition:

    @pytest.mark.parametrize(
        "root, expected_root",
        [(note, index) for index, note in enumerate(CHROMATIC_SHARPS)],
    )
    def test_root_pitch_class_for_all_chromatic_notes(self, root, expected_root):
        scale = ScaleDefinition(root, ScaleType.MAJOR)
        assert scale.root_pitch_class == expected_root

    @pytest.mark.parametrize(
        "scale_type, intervals",
        list(SCALE_FORMULAS.items()),
    )
    @pytest.mark.parametrize(
        "root, root_pc",
        [(note, index) for index, note in enumerate(CHROMATIC_SHARPS)],
    )
    def test_ordered_pitch_classes_for_all_roots_and_scales(
        self, scale_type, intervals, root, root_pc
    ):
        scale = ScaleDefinition(root, scale_type)

        expected = [(root_pc + interval) % 12 for interval in intervals]

        assert scale.ordered_pitch_classes == expected

    @pytest.mark.parametrize(
        "scale_type, intervals",
        list(SCALE_FORMULAS.items()),
    )
    @pytest.mark.parametrize("root_pc", range(12))
    def test_pitch_class_set_matches_ordered_pitch_classes(
        self, scale_type, intervals, root_pc
    ):
        root = CHROMATIC_SHARPS[root_pc]
        scale = ScaleDefinition(root, scale_type)

        assert scale.pitch_classes == set(scale.ordered_pitch_classes)

    def test_c_major_scale(self):
        scale = ScaleDefinition("C", ScaleType.MAJOR)

        assert scale.ordered_pitch_classes == [0, 2, 4, 5, 7, 9, 11]

    def test_a_natural_minor_scale(self):
        scale = ScaleDefinition("A", ScaleType.NATURAL_MINOR)

        assert scale.ordered_pitch_classes == [9, 11, 0, 2, 4, 5, 7]

    def test_e_minor_pentatonic_scale(self):
        scale = ScaleDefinition("E", ScaleType.MINOR_PENTATONIC)

        assert scale.ordered_pitch_classes == [4, 7, 9, 11, 2]

    def test_g_major_pentatonic_scale(self):
        scale = ScaleDefinition("G", ScaleType.MAJOR_PENTATONIC)

        assert scale.ordered_pitch_classes == [7, 9, 11, 2, 4]

    def test_root_note_is_normalized(self):
        scale = ScaleDefinition("  c#  ", ScaleType.MAJOR)

        assert scale.root_note == "C#"
        assert scale.root_pitch_class == 1

    def test_pitch_classes_are_within_valid_range(self):
        for scale_type in ScaleType:
            for root in CHROMATIC_SHARPS:
                scale = ScaleDefinition(root, scale_type)

                assert all(0 <= pc <= 11 for pc in scale.pitch_classes)

    def test_pitch_classes_do_not_contain_duplicates(self):
        for scale_type in ScaleType:
            for root in CHROMATIC_SHARPS:
                scale = ScaleDefinition(root, scale_type)

                assert len(scale.pitch_classes) == len(
                    scale.ordered_pitch_classes
                )

# ============================================================
# MIDI SCALE SEQUENCES
# ============================================================

class TestScaleMidiSequence:

    def test_c_major_sequence_spans_one_octave(self):
        scale = ScaleDefinition("C", ScaleType.MAJOR)

        assert scale.get_midi_sequence(48) == [
            48, 50, 52, 53, 55, 57, 59, 60
        ]

    def test_a_natural_minor_sequence_spans_one_octave(self):
        scale = ScaleDefinition("A", ScaleType.NATURAL_MINOR)

        assert scale.get_midi_sequence(57) == [
            57, 59, 60, 62, 64, 65, 67, 69
        ]

    def test_pentatonic_sequence_contains_six_notes_including_octave(self):
        scale = ScaleDefinition("E", ScaleType.MINOR_PENTATONIC)

        assert scale.get_midi_sequence(52) == [
            52, 55, 57, 59, 62, 64
        ]

    @pytest.mark.parametrize("root_midi", [-1, 116, 48.0, True, "48"])
    def test_midi_sequence_rejects_invalid_root_midi(self, root_midi):
        scale = ScaleDefinition("C", ScaleType.MAJOR)

        with pytest.raises(ValueError):
            scale.get_midi_sequence(root_midi)

    def test_midi_sequence_rejects_root_pitch_class_mismatch(self):
        scale = ScaleDefinition("C", ScaleType.MAJOR)

        with pytest.raises(ValueError, match="does not match"):
            scale.get_midi_sequence(49)
