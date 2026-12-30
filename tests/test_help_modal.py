# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for the Bragi Help modal content."""

from ui.components.modals.help_modal import HelpModal


def _sections_by_title() -> dict[str, list[str]]:
    modal = HelpModal.__new__(HelpModal)
    sections = modal._build_sections()
    result = {}

    for section in sections:
        if not hasattr(section, "content"):
            continue

        controls = section.content.controls
        title = controls[0].value
        result[title] = [row.controls[1].value for row in controls[2:]]

    return result


def test_help_covers_current_study_configurations_and_interactions():
    sections = _sections_by_title()
    study = " ".join(sections["Study"])

    for expected in (
        "37-, 61-, 73-, or 88-key keyboard",
        "fret count",
        "standard or custom tuning",
        "short note preview",
        "string/fret position directly",
        "Practice in Trainer transfers the selected note, scale, chord, or arpeggio",
        "external keyboard MIDI input is not currently supported",
    ):
        assert expected in study


def test_help_explains_tuner_configuration_and_ear_training_answer_modes():
    sections = _sections_by_title()
    tuner = " ".join(sections["Tuner"])
    ear_training = " ".join(sections["Ear Training"])

    assert "Tuner is chromatic" in tuner
    assert "rather than selecting a string target automatically" in tuner
    assert "Active Recall" in ear_training
    assert "answer guide beside the answer box" in ear_training
    assert "All four levels are selectable in this testing build" in ear_training
    assert "select an answer button" in ear_training
    assert "type your response and choose Submit Answer" in ear_training
    assert "chord arpeggio, inversion" not in ear_training


def test_help_covers_player_profiles_and_audio_input_testing():
    sections = _sections_by_title()
    utilities = " ".join(sections["Players, Instrument & Audio"])

    assert "Practice attempts and progress are saved to the active player" in utilities
    assert "If the note display does not react while you play" in utilities
    assert "system default" in utilities.lower()
    assert "ASIO on Windows" in utilities
    assert "mono input channel or stereo channel pair" in utilities
    assert "Show all available inputs" in utilities
    assert (
        "System Default follows the input selected by your operating system"
        in utilities
    )
    assert "Show technical details" in utilities
    assert "Audio Input opens the Audio Input dialog" in utilities
    assert "averages a selected stereo pair to mono for pitch detection" in utilities


def test_help_explains_vocal_trainer_academic_progression():
    sections = _sections_by_title()
    vocal = " ".join(sections["Vocal Trainer"])

    for expected in (
        "four cumulative levels: Freshman, Sophomore, Junior, and Senior",
        "Later levels remain locked until the previous level is passed",
        "The Freshman exercise workspace is currently playable",
        "microphone capture automatically",
        "at least 80%",
        "Advancement is based on demonstrated performance, not XP",
    ):
        assert expected in vocal


def test_help_modal_content_is_viewport_constrained_and_scrollable():
    import flet as ft

    modal = HelpModal()

    assert modal.content.width == 720
    assert modal.content.height == 520
    assert modal.content.max_width == 720
    assert modal.content.max_height == 520
    assert modal.content.content.scroll == ft.ScrollMode.AUTO
