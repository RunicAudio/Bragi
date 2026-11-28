import random

import pytest

from domain.ear_training_engine import (
    CHORD_INTERVALS,
    CHORD_QUALITIES_BY_LEVEL,
    INTERVAL_CATALOGUE,
    LEVEL_EXERCISES,
    EarTrainingLevel,
    EarTrainingAnswerValidator,
    EarTrainingQuestion,
    EarTrainingQuestionGenerator,
    ExerciseType,
    get_intervals_for_level,
)


@pytest.fixture
def generator():
    return EarTrainingQuestionGenerator(rng=random.Random(42))


class TestIntervalCatalogue:

    def test_catalogue_contains_thirteen_intervals(self):
        assert len(INTERVAL_CATALOGUE) == 13

    def test_level_one_contains_eight_intervals(self):
        intervals = get_intervals_for_level(
            EarTrainingLevel.FOUNDATIONS
        )
        assert len(intervals) == 8

    def test_level_two_contains_all_thirteen_intervals(self):
        intervals = get_intervals_for_level(
            EarTrainingLevel.INTERMEDIATE
        )
        assert len(intervals) == 13

    def test_level_one_excludes_tritone(self):
        intervals = get_intervals_for_level(
            EarTrainingLevel.FOUNDATIONS
        )
        assert "tritone" not in {
            interval.interval_id for interval in intervals
        }

    def test_level_two_includes_tritone(self):
        intervals = get_intervals_for_level(
            EarTrainingLevel.INTERMEDIATE
        )
        assert "tritone" in {
            interval.interval_id for interval in intervals
        }

    def test_interval_semitone_values(self):
        expected = {
            "unison": 0,
            "minor_second": 1,
            "major_second": 2,
            "minor_third": 3,
            "major_third": 4,
            "perfect_fourth": 5,
            "tritone": 6,
            "perfect_fifth": 7,
            "minor_sixth": 8,
            "major_sixth": 9,
            "minor_seventh": 10,
            "major_seventh": 11,
            "octave": 12,
        }

        actual = {
            key: interval.semitones
            for key, interval in INTERVAL_CATALOGUE.items()
        }

        assert actual == expected

    def test_compound_interval_catalogue_contains_expected_intervals(self):
        from domain.ear_training_engine import COMPOUND_INTERVAL_CATALOGUE

        assert len(COMPOUND_INTERVAL_CATALOGUE) == 12

        assert COMPOUND_INTERVAL_CATALOGUE["minor_ninth"].semitones == 13
        assert COMPOUND_INTERVAL_CATALOGUE["major_ninth"].semitones == 14
        assert COMPOUND_INTERVAL_CATALOGUE["perfect_eleventh"].semitones == 17
        assert COMPOUND_INTERVAL_CATALOGUE["perfect_fifteenth"].semitones == 24

    def test_get_compound_intervals_returns_all_compound_intervals(self):
        from domain.ear_training_engine import get_compound_intervals

        intervals = get_compound_intervals()

        assert len(intervals) == 12
        assert all(interval.semitones > 12 for interval in intervals)

class TestChordDefinitions:

    def test_all_eight_chord_qualities_are_defined(self):
        assert len(CHORD_INTERVALS) == 8

    @pytest.mark.parametrize(
        "quality, expected",
        [
            ("Major", (0, 4, 7)),
            ("Minor", (0, 3, 7)),
            ("Diminished", (0, 3, 6)),
            ("Sus4", (0, 5, 7)),
            ("Sus2", (0, 2, 7)),
            ("Dominant 7th", (0, 4, 7, 10)),
            ("Major 7th", (0, 4, 7, 11)),
            ("Minor 7th", (0, 3, 7, 10)),
        ],
    )
    def test_chord_formulas(self, quality, expected):
        assert CHORD_INTERVALS[quality] == expected

    def test_level_one_has_four_chord_qualities(self):
        assert len(
            CHORD_QUALITIES_BY_LEVEL[
                EarTrainingLevel.FOUNDATIONS
            ]
        ) == 4

    def test_level_two_has_eight_chord_qualities(self):
        assert len(
            CHORD_QUALITIES_BY_LEVEL[
                EarTrainingLevel.INTERMEDIATE
            ]
        ) == 8

    def test_level_one_excludes_extended_chords(self):
        qualities = CHORD_QUALITIES_BY_LEVEL[
            EarTrainingLevel.FOUNDATIONS
        ]

        assert "Sus2" not in qualities
        assert "Dominant 7th" not in qualities
        assert "Major 7th" not in qualities
        assert "Minor 7th" not in qualities


class TestQuestionGeneration:

    @pytest.mark.parametrize(
        "level, exercise_type",
        [
            (
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.SINGLE_NOTE,
            ),
            (
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.MELODIC_INTERVAL,
            ),
            (
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.CHORD_QUALITY,
            ),
            (
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.SINGLE_NOTE,
            ),
            (
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.MELODIC_INTERVAL,
            ),
            (
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.HARMONIC_INTERVAL,
            ),
            (
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.CHORD_QUALITY,
            ),
        ],
    )
    def test_supported_exercises_generate_questions(
        self,
        generator,
        level,
        exercise_type,
    ):
        question = generator.generate(level, exercise_type)

        assert isinstance(question, EarTrainingQuestion)
        assert question.level == level
        assert question.exercise_type == exercise_type

    def test_level_one_never_generates_harmonic_intervals(
        self,
        generator,
    ):
        with pytest.raises(ValueError):
            generator.generate(
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.HARMONIC_INTERVAL,
            )

    def test_level_three_generates_note_identification(self, generator):
        question = generator.generate(
            EarTrainingLevel.ADVANCED,
            ExerciseType.NOTE_IDENTIFICATION,
        )

        assert question.exercise_type == ExerciseType.NOTE_IDENTIFICATION
        assert len(question.midi_notes) == 1
        assert 21 <= question.midi_notes[0] <= 108
        assert len(question.answer_options) == 8
        assert question.target_answer in question.answer_options

    def test_level_four_is_not_yet_implemented(self, generator):
        with pytest.raises(ValueError):
            generator.generate(EarTrainingLevel.ACTIVE_RECALL)

    def test_invalid_level_type_is_rejected(self, generator):
        with pytest.raises(TypeError):
            generator.generate(5)

    def test_all_generated_notes_stay_within_piano_range(
        self,
        generator,
    ):
        for level in (
            EarTrainingLevel.FOUNDATIONS,
            EarTrainingLevel.INTERMEDIATE,
        ):
            for _ in range(200):
                question = generator.generate(level)

                assert all(
                    21 <= note <= 108
                    for note in question.midi_notes
                )


class TestSingleNoteGeneration:

    def test_level_one_identifies_pitch_class(self, generator):
        question = generator.generate(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.SINGLE_NOTE,
        )

        assert len(question.midi_notes) == 1
        assert len(question.target_answer) <= 2
        assert question.target_answer in question.answer_options

    def test_level_two_identifies_exact_octave(self, generator):
        question = generator.generate(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.SINGLE_NOTE,
        )

        assert len(question.midi_notes) == 1
        assert question.target_answer[-1].isdigit()
        assert question.target_answer in question.answer_options

    def test_level_two_options_share_target_octave(self, generator):
        question = generator.generate(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.SINGLE_NOTE,
        )

        target_octave = question.target_answer[-1]

        assert all(
            option[-1] == target_octave
            for option in question.answer_options
        )


class TestIntervalGeneration:

    @pytest.mark.parametrize(
        "level, exercise_type",
        [
            (
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.MELODIC_INTERVAL,
            ),
            (
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.MELODIC_INTERVAL,
            ),
            (
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.HARMONIC_INTERVAL,
            ),
        ],
    )
    def test_generated_interval_has_correct_distance(
        self,
        generator,
        level,
        exercise_type,
    ):
        for _ in range(100):
            question = generator.generate(level, exercise_type)

            interval = INTERVAL_CATALOGUE[question.interval_id]
            first, second = question.midi_notes

            assert abs(second - first) == interval.semitones

    def test_melodic_intervals_have_two_notes(self, generator):
        question = generator.generate(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.MELODIC_INTERVAL,
        )

        assert len(question.midi_notes) == 2

    def test_melodic_interval_direction_matches_prompt(self, generator):
        for _ in range(100):
            question = generator.generate(
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.MELODIC_INTERVAL,
            )

            first, second = question.midi_notes

            if "ascending" in question.prompt:
                assert second >= first
            else:
                assert second <= first

    def test_harmonic_intervals_are_ordered_low_to_high(self, generator):
        question = generator.generate(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.HARMONIC_INTERVAL,
        )

        first, second = question.midi_notes
        assert first <= second

    def test_advanced_interval_identification_generation(self, generator):
        for _ in range(100):
            question = generator.generate(
                EarTrainingLevel.ADVANCED,
                ExerciseType.INTERVAL_IDENTIFICATION,
            )

            assert len(question.midi_notes) == 2
            assert len(question.answer_options) == 8
            assert question.target_answer in question.answer_options
            assert question.starting_note == question.midi_notes[0]
            assert question.interval_id is not None

            interval = INTERVAL_CATALOGUE[question.interval_id]

            assert abs(
                question.midi_notes[1] - question.midi_notes[0]
            ) == interval.semitones

            assert all(21 <= note <= 108 for note in question.midi_notes)

    def test_advanced_interval_identification_has_directional_prompt(
        self,
        generator,
    ):
        directions = set()

        for _ in range(100):
            question = generator.generate(
                EarTrainingLevel.ADVANCED,
                ExerciseType.INTERVAL_IDENTIFICATION,
            )

            directions.add(question.prompt)

        assert len(directions) == 2


class TestChordGeneration:

    @pytest.mark.parametrize(
        "level",
        [
            EarTrainingLevel.FOUNDATIONS,
            EarTrainingLevel.INTERMEDIATE,
        ],
    )
    def test_generated_chord_matches_its_formula(
        self,
        generator,
        level,
    ):
        for _ in range(100):
            question = generator.generate(
                level,
                ExerciseType.CHORD_QUALITY,
            )

            expected_offsets = CHORD_INTERVALS[
                question.chord_quality
            ]

            root = question.midi_notes[0]

            expected_notes = tuple(
                root + offset
                for offset in expected_offsets
            )

            assert question.midi_notes == expected_notes
            assert question.target_answer == question.chord_quality

    def test_level_one_only_generates_basic_qualities(self, generator):
        allowed = set(
            CHORD_QUALITIES_BY_LEVEL[
                EarTrainingLevel.FOUNDATIONS
            ]
        )

        for _ in range(100):
            question = generator.generate(
                EarTrainingLevel.FOUNDATIONS,
                ExerciseType.CHORD_QUALITY,
            )

            assert question.chord_quality in allowed

    def test_level_two_can_generate_all_eight_qualities(self):
        generator = EarTrainingQuestionGenerator(
            rng=random.Random(12345)
        )

        generated = {
            generator.generate(
                EarTrainingLevel.INTERMEDIATE,
                ExerciseType.CHORD_QUALITY,
            ).chord_quality
            for _ in range(1000)
        }

        assert generated == set(CHORD_INTERVALS.keys())


class TestQuestionValidation:

    def test_empty_prompt_is_rejected(self):
        with pytest.raises(ValueError):
            EarTrainingQuestion(
                level=EarTrainingLevel.FOUNDATIONS,
                exercise_type=ExerciseType.SINGLE_NOTE,
                prompt=" ",
                target_answer="C",
                midi_notes=(60,),
            )

    def test_empty_target_answer_is_rejected(self):
        with pytest.raises(ValueError):
            EarTrainingQuestion(
                level=EarTrainingLevel.FOUNDATIONS,
                exercise_type=ExerciseType.SINGLE_NOTE,
                prompt="Identify the pitch.",
                target_answer=" ",
                midi_notes=(60,),
            )

    def test_empty_midi_notes_are_rejected(self):
        with pytest.raises(ValueError):
            EarTrainingQuestion(
                level=EarTrainingLevel.FOUNDATIONS,
                exercise_type=ExerciseType.SINGLE_NOTE,
                prompt="Identify the pitch.",
                target_answer="C",
                midi_notes=(),
            )

    @pytest.mark.parametrize(
        "midi_number",
        [20, 109, -1, 200, True, 60.5],
    )
    def test_invalid_midi_notes_are_rejected(self, midi_number):
        with pytest.raises(ValueError):
            EarTrainingQuestion(
                level=EarTrainingLevel.FOUNDATIONS,
                exercise_type=ExerciseType.SINGLE_NOTE,
                prompt="Identify the pitch.",
                target_answer="C",
                midi_notes=(midi_number,),
            )

    def test_target_must_be_an_available_option(self):
        with pytest.raises(ValueError):
            EarTrainingQuestion(
                level=EarTrainingLevel.FOUNDATIONS,
                exercise_type=ExerciseType.SINGLE_NOTE,
                prompt="Identify the pitch.",
                target_answer="C",
                midi_notes=(60,),
                answer_options=("D", "E", "F"),
            )


class TestDeterministicGeneration:

    def test_same_seed_generates_same_questions(self):
        first = EarTrainingQuestionGenerator(
            rng=random.Random(1234)
        )
        second = EarTrainingQuestionGenerator(
            rng=random.Random(1234)
        )

        first_questions = [
            first.generate(EarTrainingLevel.INTERMEDIATE)
            for _ in range(20)
        ]

        second_questions = [
            second.generate(EarTrainingLevel.INTERMEDIATE)
            for _ in range(20)
        ]

        assert first_questions == second_questions

class TestEarTrainingAnswerValidator:

    @staticmethod
    def make_question(level, exercise_type, target, midi_notes):
        return EarTrainingQuestion(
            level=level,
            exercise_type=exercise_type,
            prompt="Test question",
            target_answer=target,
            midi_notes=midi_notes,
        )

    @pytest.mark.parametrize(
        "answer",
        ["C#", "Db", "C♯", "D♭", "C#4"],
    )
    def test_foundations_accepts_enharmonic_pitch_classes(self, answer):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.SINGLE_NOTE,
            "C#",
            (61,),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["C4", "B#3", "C♮4"],
    )
    def test_intermediate_accepts_enharmonic_notes(self, answer):
        question = self.make_question(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.SINGLE_NOTE,
            "C4",
            (60,),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["C3", "C5", "B3", "D4", "", "invalid"],
    )
    def test_intermediate_rejects_wrong_notes(self, answer):
        question = self.make_question(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.SINGLE_NOTE,
            "C4",
            (60,),
        )

        assert not EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["C", "C4", "C5"],
    )
    def test_foundations_accepts_octave_variations(self, answer):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.SINGLE_NOTE,
            "C",
            (60,),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["M3", "maj3", "Major Third", "major third"],
    )
    def test_major_third_notation(self, answer):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.MELODIC_INTERVAL,
            "Major Third",
            (60, 64),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["m3", "Minor Third", "minor third"],
    )
    def test_minor_third_notation(self, answer):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.MELODIC_INTERVAL,
            "Minor Third",
            (60, 63),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    def test_major_and_minor_thirds_are_not_confused(self):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.MELODIC_INTERVAL,
            "Major Third",
            (60, 64),
        )

        assert not EarTrainingAnswerValidator.validate(question, "m3")

    @pytest.mark.parametrize(
        "answer",
        ["P8", "Octave", "Perfect Octave"],
    )
    def test_perfect_octave_notation(self, answer):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.MELODIC_INTERVAL,
            "Perfect Octave",
            (60, 72),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["A4", "d5", "Tritone", "Augmented Fourth", "Diminished Fifth"],
    )
    def test_tritone_aliases(self, answer):
        question = self.make_question(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.HARMONIC_INTERVAL,
            "Tritone",
            (60, 66),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    def test_wrong_interval_is_rejected(self):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.MELODIC_INTERVAL,
            "Major Third",
            (60, 64),
        )

        assert not EarTrainingAnswerValidator.validate(
            question,
            "Perfect Fifth",
        )

    @pytest.mark.parametrize(
        "answer",
        ["Major", "major", "Major Triad", "maj"],
    )
    def test_major_chord_aliases(self, answer):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.CHORD_QUALITY,
            "Major",
            (60, 64, 67),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    @pytest.mark.parametrize(
        "answer",
        ["Dominant 7th", "Dominant Seventh", "dom7", "7"],
    )
    def test_dominant_seventh_aliases(self, answer):
        question = self.make_question(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.CHORD_QUALITY,
            "Dominant 7th",
            (60, 64, 67, 70),
        )

        assert EarTrainingAnswerValidator.validate(question, answer)

    def test_wrong_chord_quality_is_rejected(self):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.CHORD_QUALITY,
            "Major",
            (60, 64, 67),
        )

        assert not EarTrainingAnswerValidator.validate(question, "Minor")

    @pytest.mark.parametrize(
        "answer",
        ["", "   ", "not a note", "C##999", "H4"],
    )
    def test_invalid_note_answers_are_rejected(self, answer):
        question = self.make_question(
            EarTrainingLevel.INTERMEDIATE,
            ExerciseType.SINGLE_NOTE,
            "C4",
            (60,),
        )

        assert not EarTrainingAnswerValidator.validate(question, answer)

    def test_non_string_answer_is_rejected(self):
        question = self.make_question(
            EarTrainingLevel.FOUNDATIONS,
            ExerciseType.SINGLE_NOTE,
            "C",
            (60,),
        )

        assert not EarTrainingAnswerValidator.validate(question, None)

    def test_advanced_interval_identification_accepts_correct_answer(self):
        question = EarTrainingQuestion(
            level=EarTrainingLevel.ADVANCED,
            exercise_type=ExerciseType.INTERVAL_IDENTIFICATION,
            prompt="Identify the starting note and interval.",
            target_answer="C4 - Major Third",
            midi_notes=(60, 64),
            answer_options=(
                "C4 - Major Third",
                "C4 - Minor Third",
            ),
            starting_note=60,
            interval_id="major_third",
        )

        assert EarTrainingAnswerValidator.validate(
            question,
            "C4 - Major Third",
        )

    def test_advanced_interval_identification_accepts_enharmonic_note(self):
        question = EarTrainingQuestion(
            level=EarTrainingLevel.ADVANCED,
            exercise_type=ExerciseType.INTERVAL_IDENTIFICATION,
            prompt="Identify the starting note and interval.",
            target_answer="C4 - Major Third",
            midi_notes=(60, 64),
            answer_options=(
                "C4 - Major Third",
                "C4 - Minor Third",
            ),
            starting_note=60,
            interval_id="major_third",
        )

        assert EarTrainingAnswerValidator.validate(
            question,
            "B#3 - Major Third",
        )

    def test_advanced_interval_identification_rejects_wrong_starting_note(self):
        question = EarTrainingQuestion(
            level=EarTrainingLevel.ADVANCED,
            exercise_type=ExerciseType.INTERVAL_IDENTIFICATION,
            prompt="Identify the starting note and interval.",
            target_answer="C4 - Major Third",
            midi_notes=(60, 64),
            answer_options=(
                "C4 - Major Third",
                "C4 - Minor Third",
            ),
            starting_note=60,
            interval_id="major_third",
        )

        assert not EarTrainingAnswerValidator.validate(
            question,
            "D4 - Major Third",
        )
