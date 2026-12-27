# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Show music theory and fretboard hints for the current exercise."""

import flet as ft

from core.app_state import AppState, TrainerSubMode
from domain.chord_definitions import get_chord_pitch_classes
from domain.chord_theory import CHORD_FORMULAS, explain_chord
from domain.fretboard_engine import FretboardEngine
from domain.music_theory import CHROMATIC_FLATS, CHROMATIC_SHARPS, MusicTheory
from domain.note_spelling import spell_interval
from domain.scale_definitions import SCALE_FORMULAS, ScaleType
from ui.components.fretboard_visualizer import FretboardVisualizer

SCALE_DEGREES = {
    ScaleType.MAJOR: ["1", "2", "3", "4", "5", "6", "7"],
    ScaleType.NATURAL_MINOR: ["1", "2", "b3", "4", "5", "b6", "b7"],
    ScaleType.MAJOR_PENTATONIC: ["1", "2", "3", "5", "6"],
    ScaleType.MINOR_PENTATONIC: ["1", "b3", "4", "5", "b7"],
}

SCALE_INTERVAL_NUMBERS = {
    ScaleType.MAJOR: [1, 2, 3, 4, 5, 6, 7],
    ScaleType.NATURAL_MINOR: [1, 2, 3, 4, 5, 6, 7],
    ScaleType.MAJOR_PENTATONIC: [1, 2, 3, 5, 6],
    ScaleType.MINOR_PENTATONIC: [1, 3, 4, 5, 7],
}

CHORD_APPLICATIONS = {
    "Major": "A stable, resolved sound used widely in major-key progressions.",
    "Minor": "A darker, more subdued color common in minor keys and modal writing.",
    "Dominant 7th": "Creates tension that commonly resolves down a fifth to its tonic.",
    "Major 7th": "A smooth, colorful major sonority often used in jazz, soul, and R&B.",
    "Minor 7th": "A mellow minor sound used in jazz, funk, soul, and minor-key grooves.",
    "Sus4": "Suspends the third; often resolves by moving the fourth down to the third.",
    "Sus2": "An open sound that avoids defining major or minor.",
    "Diminished": "A tense, unstable sound often used as a passing or leading-tone chord.",
}


class HintModal(ft.AlertDialog):
    """Scrollable, mode-specific theory and practical fretboard guidance."""

    def __init__(self) -> None:
        self.app_state = AppState.get_instance()
        self.mode = self.app_state.trainer_mode
        self.is_single_note = self.mode == TrainerSubMode.SINGLE_NOTE
        self.is_scale = self.mode == TrainerSubMode.SCALE_RECOGNITION
        self.is_arpeggio = self.mode == TrainerSubMode.ARPEGGIO_CHORD
        self._hint_index = 0
        self._chord_explanation = None

        if self.is_single_note:
            title = f"Hint & Theory: {self.app_state.target_note_name}"
            content = self._build_single_note_content()
            actions = [self._button("Got It", self._close)]
        elif self.is_scale:
            title = f"Hint & Theory: {self.app_state.target_scale_name}"
            content = self._build_scale_content()
            actions = [self._button("Got It", self._close)]
        else:
            title = "Hint & Theory: Chord Challenge"
            root, quality = self._parse_chord_name(self.app_state.target_chord_name)
            self._chord_explanation = explain_chord(root, quality)
            content = self._build_chord_intro()
            actions = self._build_chord_actions()

        super().__init__(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.LIGHTBULB, color=ft.Colors.AMBER_400),
                    ft.Text(title, weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=self._scrollable(content),
            actions=actions,
            actions_alignment=ft.MainAxisAlignment.END,
        )

    @staticmethod
    def _button(label: str, callback) -> ft.Button:
        return ft.Button(content=ft.Text(label), on_click=callback)

    @staticmethod
    def _section(title: str, *controls: ft.Control) -> list[ft.Control]:
        return [
            ft.Text(
                title,
                size=15,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.CYAN_300,
            ),
            *controls,
            ft.Divider(),
        ]

    @staticmethod
    def _body(text: str, size: int = 13) -> ft.Text:
        return ft.Text(
            text, size=size, color=ft.Colors.with_opacity(0.92, ft.Colors.WHITE)
        )

    @staticmethod
    def _scrollable(content: ft.Control) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                controls=[content],
                tight=True,
                spacing=10,
                scroll=ft.ScrollMode.AUTO,
            ),
            width=650,
            height=590,
            padding=14,
        )

    @staticmethod
    def _parse_chord_name(chord_name: str) -> tuple[str, str]:
        for quality in sorted(CHORD_FORMULAS, key=len, reverse=True):
            suffix = f" {quality}"
            if chord_name.endswith(suffix):
                return chord_name[: -len(suffix)], quality
        raise ValueError(f"Unsupported chord name: {chord_name}")

    def _fretboard_positions(self, pitch_class: int) -> list[str]:
        configuration = self.app_state.instrument_configuration
        engine = FretboardEngine(configuration)
        return [
            f"String {position.string_number}, fret {position.fret} "
            f"({position.note_name})"
            for position in engine.find_pitch_class_positions(pitch_class)
        ]

    def _build_single_note_content(self) -> ft.Control:
        note_name = self.app_state.target_note_name
        midi_number = self.app_state.target_midi_number
        pitch_class = midi_number % 12
        flat_name = CHROMATIC_FLATS[pitch_class]
        sharp_name = CHROMATIC_SHARPS[pitch_class]
        string_number = self.app_state.target_string_num
        configuration = self.app_state.instrument_configuration

        try:
            string = configuration.get_string(string_number)
            fret = string.start_fret + midi_number - string.midi_number
            location = (
                f"String {string_number} is tuned to {string.note_name}; "
                f"the target is at fret {fret}."
            )
        except (ValueError, AttributeError):
            location = f"Assigned string: {string_number}."

        positions = self._fretboard_positions(pitch_class)
        position_text = (
            "\n".join(positions[:18])
            if positions
            else "No positions found in the current instrument range."
        )
        if len(positions) > 18:
            position_text += f"\n…and {len(positions) - 18} more positions."

        interval_names = [
            "Root / unison",
            "Minor 2nd",
            "Major 2nd",
            "Minor 3rd",
            "Major 3rd",
            "Perfect 4th",
            "Tritone",
            "Perfect 5th",
            "Minor 6th",
            "Major 6th",
            "Minor 7th",
            "Major 7th",
        ]
        interval_from_c = interval_names[pitch_class]

        controls = []
        controls += self._section(
            "Target note",
            self._body(f"{note_name} · MIDI {midi_number} · pitch class {pitch_class}"),
            self._body(
                f"Enharmonic spelling: {sharp_name} and {flat_name} share the same "
                "equal-tempered pitch. The preferred written name depends on key "
                "and harmonic context."
            ),
            self._body(f"Interval from C: {interval_from_c}."),
        )
        controls += self._section(
            "Fretboard location",
            self._body(location),
            self._body("Other locations for this pitch class in the current tuning:"),
            self._body(position_text),
        )
        controls += self._section(
            "Fretboard map",
            self._body(
                "Other positions of the target pitch class are highlighted in cyan; the exact target note is marked in amber. The map displays up to fret 12."
                "fretboard. The amber cell marks the exact target MIDI note."
            ),
            FretboardVisualizer(
                configuration,
                pitch_classes={pitch_class},
                target_midi_number=midi_number,
                target_string_number=string_number,
                end_fret=min(12, configuration.fret_count),
                display_width=600,
            ),
        )
        controls += self._section(
            "Musical application",
            self._body(
                "Find the same pitch in at least two positions, then play it as "
                "a root, third, fifth, and seventh against different backing chords. "
                "The note's function changes with the harmony beneath it."
            ),
            self._body(
                "Practice: play the target, sing it, then locate it on an adjacent "
                "string without looking. Repeat in another octave."
            ),
        )
        return ft.Column(controls=controls, tight=True, spacing=8)

    def _build_scale_content(self) -> ft.Control:
        scale_name = self.app_state.target_scale_name
        scale_type = next(
            (
                candidate
                for candidate in ScaleType
                if scale_name.endswith(candidate.value)
            ),
            ScaleType.MAJOR,
        )
        root = scale_name[: -len(scale_type.value)].strip()
        offsets = SCALE_FORMULAS[scale_type]
        degrees = SCALE_DEGREES[scale_type]
        interval_numbers = SCALE_INTERVAL_NUMBERS[scale_type]

        scale_notes = []
        for degree, interval_number, semitones in zip(
            degrees, interval_numbers, offsets
        ):
            note = spell_interval(root, interval_number, semitones)
            scale_notes.append(f"{degree}  {note}")

        if scale_type == ScaleType.MAJOR:
            characteristic = (
                "The major 3rd and major 7th establish the bright major sound."
            )
            use = "Use it for major-key melodies, chord-tone connections, and major-key improvisation."
        elif scale_type == ScaleType.NATURAL_MINOR:
            characteristic = "The b3, b6, and b7 create the natural-minor color."
            use = "Use it over minor-key progressions; emphasize the root, b3, and fifth to outline the tonic minor sound."
        elif scale_type == ScaleType.MAJOR_PENTATONIC:
            characteristic = "The five-note collection omits the 4th and 7th, reducing semitone tension."
            use = "Use it for open, consonant melodies over major chords and major-key grooves."
        else:
            characteristic = "The b3 and b7 define the minor-pentatonic blues/rock sound; the 4th adds a suspended color."
            use = "Use it for blues, rock, and minor-key lead phrasing. Add the blues b5 as a separate passing color when appropriate."

        formula = " – ".join(str(value) for value in offsets) + " – 12"
        controls = []
        controls += self._section(
            "Scale formula",
            self._body(f"{scale_name}: semitone offsets from the root = {formula}."),
            self._body(
                "Scale degrees and correctly spelled notes: "
                + "   ·   ".join(scale_notes)
            ),
        )
        scale_pitch_classes = {
            (MusicTheory.note_to_pitch_class(root) + offset) % 12 for offset in offsets
        }
        controls += self._section(
            "Fretboard map",
            self._body(
                "Scale tones are highlighted in cyan; the current target note is marked in amber. The map displays up to fret 12. Zoom and drag to inspect positions within that range."
                "fretboard. Zoom and drag to inspect note positions more closely "
                "within the displayed fret range."
            ),
            FretboardVisualizer(
                self.app_state.instrument_configuration,
                pitch_classes=scale_pitch_classes,
                target_midi_number=self.app_state.target_midi_number,
                end_fret=min(12, self.app_state.instrument_configuration.fret_count),
                display_width=600,
            ),
        )
        controls += self._section(
            "Characteristic sound",
            self._body(characteristic),
            self._body(
                "Current step: "
                + self.app_state.target_note_name
                + ". The exercise moves through the scale one note at a time."
            ),
        )
        controls += self._section(
            "Instrument application",
            self._body(use),
            self._body(
                "Practice the scale in one position first. Then connect it to "
                "a neighboring position, say each scale degree aloud, and make "
                "short phrases that resolve to the root or a chord tone."
            ),
        )
        return ft.Column(controls=controls, tight=True, spacing=8)

    def _build_chord_fretboard_section(self) -> list[ft.Control]:
        """Show every chord tone across the configured instrument fretboard."""
        explanation = self._chord_explanation
        root, quality = self._parse_chord_name(self.app_state.target_chord_name)
        chord_pitch_classes = set(get_chord_pitch_classes(root, quality))
        map_title = "Arpeggio notes" if self.is_arpeggio else "Chord notes"

        return self._section(
            "Fretboard map",
            self._body(
                f"{map_title} are highlighted in cyan across the configured fretboard. "
                "The map displays up to fret 12; zoom and drag to inspect positions."
            ),
            self._body(
                "Every occurrence of these chord tones is highlighted across "
                "the configured fretboard."
            ),
            FretboardVisualizer(
                self.app_state.instrument_configuration,
                pitch_classes=chord_pitch_classes,
                end_fret=min(12, self.app_state.instrument_configuration.fret_count),
                display_width=600,
            ),
        )

    def _build_chord_intro(self) -> ft.Control:
        explanation = self._chord_explanation
        action = (
            "Pick the chord tones separately and let each note ring clearly."
            if self.is_arpeggio
            else "Strum slowly and listen for every chord tone to speak clearly."
        )
        controls = [
            *self._section(
                "Build your understanding",
                self._body(
                    "Target: identify the chord root and quality from the exercise."
                ),
                self._body(
                    "Use the highlighted chord-tone positions on the fretboard "
                    "as a visual reference, then reveal the note-by-note explanation when ready."
                ),
                self._body(action),
            ),
            *self._build_chord_fretboard_section(),
            self._body(
                "Choose Guide Me for progressive clues or Show Me the Answer for the full theory breakdown."
            ),
        ]
        return ft.Column(controls=controls, tight=True, spacing=8)

    def _build_chord_actions(self) -> list[ft.Control]:
        return [
            ft.Button(
                content=ft.Text("Guide Me"),
                icon=ft.Icons.LIGHTBULB_OUTLINE,
                on_click=self._show_next_hint,
            ),
            ft.Button(
                content=ft.Text("Show Me the Answer"),
                icon=ft.Icons.VISIBILITY,
                on_click=self._show_answer,
            ),
            self._button("Close", self._close),
        ]

    def _show_next_hint(self, e: ft.ControlEvent) -> None:
        hints = self._chord_explanation.hints
        if self._hint_index >= len(hints):
            return

        visible = []
        for index, hint in enumerate(hints[: self._hint_index + 1]):
            visible.extend(
                [
                    ft.Text(
                        f"Hint {index + 1}",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.CYAN_300,
                    ),
                    self._body(hint),
                ]
            )
        self._hint_index += 1

        self.content = self._scrollable(
            ft.Column(
                controls=[
                    *self._section("Guided hints", *visible),
                    *self._build_chord_fretboard_section(),
                    self._body(
                        "Use the clues to identify the chord before revealing the full answer."
                    ),
                ],
                tight=True,
                spacing=8,
            )
        )
        self.actions = [
            ft.Button(
                content=ft.Text(
                    "All Hints Shown" if self._hint_index >= len(hints) else "Next Hint"
                ),
                icon=ft.Icons.LIGHTBULB_OUTLINE,
                disabled=self._hint_index >= len(hints),
                on_click=self._show_next_hint,
            ),
            ft.Button(
                content=ft.Text("Show Me the Answer"),
                icon=ft.Icons.VISIBILITY,
                on_click=self._show_answer,
            ),
            self._button("Close", self._close),
        ]
        self.update()

    def _show_answer(self, e: ft.ControlEvent) -> None:
        explanation = self._chord_explanation
        formula = " – ".join(degree.replace("b", "♭") for degree in explanation.formula)

        tone_cards = []
        for tone in explanation.tones:
            degree = tone.formula_degree.replace("b", "♭")
            tone_cards.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                tone.note_name,
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.CYAN_300,
                            ),
                            self._body(
                                f"{degree} · {tone.interval_name} · {tone.semitones_from_root} semitones"
                            ),
                        ],
                        spacing=3,
                        tight=True,
                    ),
                    padding=9,
                    border=ft.Border.all(
                        1, ft.Colors.with_opacity(0.25, ft.Colors.WHITE)
                    ),
                    border_radius=8,
                )
            )

        first_inversion = explanation.tones[1]
        second_inversion = explanation.tones[2]
        inversion_text = (
            "Root position: root in the bass. "
            f"First inversion: {first_inversion.note_name} "
            f"({first_inversion.formula_degree.replace('b', '♭')}) in the bass. "
            f"Second inversion: {second_inversion.note_name} "
            f"({second_inversion.formula_degree.replace('b', '♭')}) in the bass."
        )
        if len(explanation.tones) == 4:
            seventh = explanation.tones[3]
            inversion_text += (
                f" Third inversion: {seventh.note_name} "
                f"({seventh.formula_degree.replace('b', '♭')}) in the bass."
            )

        arpeggio_text = (
            f"Arpeggio sequence: play the chord tones one at a time in order "
            f"({formula}). Reverse the sequence, then skip between chord tones "
            "to build intervallic patterns."
        )
        if self.is_arpeggio:
            practical_text = (
                arpeggio_text
                + " The accumulated notes should outline the same pitch-class set as the parent chord."
            )
        else:
            practical_text = (
                "On your configured fretted instrument, identify the root on a low string, "
                "then locate the remaining chord tones on nearby strings. "
                "Compare a compact voicing with a spread voicing."
            )

        controls = []
        controls += self._section(
            "Chord structure",
            self._body(f"{explanation.chord_name} · formula {formula}"),
            self._body(f"Reference context: {explanation.reference_context}."),
            ft.ResponsiveRow(controls=tone_cards, spacing=8, run_spacing=8),
            self._body(explanation.construction_explanation),
        )
        controls += self._build_chord_fretboard_section()
        controls += self._section(
            "Inversions and voice leading",
            self._body(inversion_text),
            self._body(
                "On your configured fretted instrument, keep common tones in place where possible and move "
                "the other chord tones to the nearest available notes. This "
                "creates smoother voice leading than moving every note randomly."
            ),
        )
        controls += self._section(
            "Musical use and practice",
            self._body(
                CHORD_APPLICATIONS.get(
                    explanation.quality,
                    "Use the chord according to its harmonic context.",
                )
            ),
            self._body(practical_text),
        )

        self.content = self._scrollable(
            ft.Column(controls=controls, tight=True, spacing=8)
        )
        self.actions = [self._button("Close", self._close)]
        self.update()

    def _close(self, e: ft.ControlEvent) -> None:
        target_page = e.page or self.page
        if target_page is not None:
            target_page.pop_dialog()
