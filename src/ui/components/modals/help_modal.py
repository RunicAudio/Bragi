# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Explain how to use each part of Bragi."""

import flet as ft


class HelpModal(ft.AlertDialog):
    """Scrollable, beginner-friendly guide to using Bragi."""

    def __init__(self) -> None:
        super().__init__(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.HELP_OUTLINE, color=ft.Colors.CYAN_300),
                    ft.Text("Bragi Help", weight=ft.FontWeight.BOLD),
                ],
                spacing=8,
            ),
            content=ft.Container(
                content=ft.Column(
                    controls=self._build_sections(),
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,
                    tight=True,
                ),
                width=720,
                height=620,
                padding=ft.Padding.only(left=8, right=8, top=4, bottom=8),
            ),
            actions=[
                ft.Button(
                    content=ft.Text("Got It"),
                    on_click=self._close,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

    @staticmethod
    def _section(title: str, description: str, bullets: list[str]) -> ft.Control:
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        title,
                        size=17,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.CYAN_300,
                    ),
                    ft.Text(
                        description,
                        size=13,
                        color=ft.Colors.WHITE,
                    ),
                    *[
                        ft.Row(
                            controls=[
                                ft.Text("•", color=ft.Colors.AMBER_300, size=15),
                                ft.Text(
                                    bullet,
                                    size=13,
                                    color=ft.Colors.with_opacity(0.92, ft.Colors.WHITE),
                                    expand=True,
                                ),
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            spacing=8,
                        )
                        for bullet in bullets
                    ],
                ],
                spacing=7,
                tight=True,
            ),
            padding=12,
            border=ft.Border.all(
                1,
                ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
            ),
            border_radius=10,
            bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),
        )

    def _build_sections(self) -> list[ft.Control]:
        return [
            ft.Text(
                "Welcome to Bragi! Choose a page from the navigation bar at the top of the window "
                "or use the Home screen shortcuts. You can open this "
                "guide whenever you need help.",
                size=14,
                color=ft.Colors.WHITE,
            ),
            self._section(
                "Home",
                "Home is your starting point. Use its shortcuts or the top navigation bar to open the learning and practice tools.",
                [
                    "Select Trainer to practise notes, chords, and scales with your instrument.",
                    "Open Study to explore notes on a keyboard or fretboard. Use Config to select the exact instrument setup.",
                    "Select Tuner to check whether your instrument strings are in tune.",
                    "Select Ear Training to practise hearing and naming notes, intervals, and chords.",
                    "Select Analytics to see your practice results and progress.",
                ],
            ),
            self._section(
                "Trainer",
                "Trainer listens to your instrument through the microphone or audio input you select. "
                "Choose a practice mode with Change Training Mode.",
                [
                    "Single Note: play the note shown on screen. Bragi checks the detected pitch against the target note and assigned string.",
                    "Strummed Chord: play all the notes of the displayed chord together in one strum.",
                    "Arpeggio Chord: play the notes of the displayed chord one at a time, letting them ring.",
                    "Scale Recognition: play each note Bragi asks for, one after another, to complete the scale.",
                    "Watch Live Detected to see the pitch Bragi is hearing. Use Skip Target for a new challenge or Hint & Theory for note, scale, or chord theory and fretboard guidance. "
                    "Open Training Settings to change Auto-Advance Timing. This sets how long a detected note must remain in tune before Bragi advances; the hold can be adjusted from 0.2 to 3.0 seconds.",
                ],
            ),
            self._section(
                "Study",
                "Study lets you explore single notes, scales, chords, and arpeggios on a keyboard or configured fretboard.",
                [
                    "Choose Keyboard or Fretboard in the Study instrument dropdown. In Config, choose a 37-, 61-, 73-, or 88-key keyboard, or set the fretboard instrument, string count, fret count, and standard or custom tuning. Choose Single Notes, Scales, Chords, or Arpeggios, then select a root note and (when applicable) a scale or chord quality.",
                    "Select any white or black key to update the note name and MIDI number in the Study selection panel. Selecting a key or fretboard position also plays a short note preview.",
                    "Use the horizontal scrollbar to explore the full keyboard when the window is narrow. In Fretboard mode, select a string/fret position directly; zoom and drag to inspect the fretboard.",
                    "The instrument label shows the active keyboard range or fretboard configuration. Practice in Trainer transfers the selected note, scale, chord, or arpeggio into the matching Trainer exercise. Study previews notes internally; external keyboard MIDI input is not currently supported.",
                ],
            ),
            self._section(
                "Vocal Trainer",
                "Vocal Trainer is a progressive vocal-skills curriculum organized into four academic levels.",
                [
                    "Freshman, Sophomore, Junior, and Senior Vocalist levels build cumulatively. Freshman is the starting level; later levels remain locked until the previous level is passed.",
                    "Each level requires completion of its listed exercises. Advancement requires an overall assessment score of at least 80%, demonstrating ability rather than accumulating XP.",
                    "The current view introduces the curriculum and level requirements. Live microphone exercises, performance recording, and saved progression are being implemented in stages.",
                ],
            ),
            self._section(
                "Tuner",
                "Tuner helps you tune one string at a time.",
                [
                    "Tuner is chromatic: it displays the pitch it hears rather than selecting a string target automatically. Know the intended open-string note for your instrument's tuning before adjusting it.",
                    "Play one open string and wait for Bragi to show the note name.",
                    "Watch the needle: move your tuning peg until it is near the centre.",
                    "The cents number shows how far the note is from the correct pitch. A negative number is flat; a positive number is sharp.",
                    "Tune each string, one at a time. Stop playing briefly if the display needs to settle.",
                ],
            ),
            self._section(
                "Ear Training",
                "Ear Training plays sounds for you. Listen, then choose an answer or type one. "
                "You do not need to plug in a guitar to use this page.",
                [
                    "Foundations — Single Pitch: hear one note and choose its name. Melodic Intervals: hear two notes one after the other and identify the distance between them. Chord Quality: listen to a chord and decide whether its sound is major, minor, or another basic type.",
                    "Intermediate — Note Identification: name the note, including its octave. Melodic Intervals: identify the distance between notes played in sequence. Harmonic Intervals: identify two notes played together. Chord Quality and Chord Arpeggios: recognize a chord's sound, first as a chord and then as notes played one by one.",
                    "Advanced — Interval Identification: identify an interval and its starting note. Compound Intervals: recognize intervals that stretch beyond one octave. Chord Identification: name a chord's root and quality. Chord Inversions: hear which chord note is at the bottom.",
                    "Active Recall — answer without multiple-choice buttons. Type the note, interval, chord, inversion, or compound interval you hear. Use the answer guide beside the answer box for the required format and examples.",
                    "Choose a curriculum level, then choose one of the exercises available at that level. All four levels are selectable in this testing build; the progression indicator still tracks level-unlock progress. A question plays automatically when you open the page or choose a new question. Use Replay Audio to hear it again. For multiple-choice levels, select an answer button; in Active Recall, type your response and choose Submit Answer. Select Next Question when you are ready to continue.",
                ],
            ),
            self._section(
                "Analytics",
                "Analytics is your practice report. It helps you see what is improving and what needs more work.",
                [
                    "Practice Attempts shows how many exercises you have tried; Overall Accuracy shows how often you were correct.",
                    "Average Response shows how quickly you answer, and Correct-Answer Streak shows your current run of correct answers.",
                    "Performance sections compare your results across Trainer modes, targets, and Ear Training exercises.",
                    "Weak Areas can help you choose what to practise next. A small number of attempts may not tell the whole story, so keep practising.",
                    "XP, levels, badges, and the Hero Level Challenge give you goals to work toward as you practise.",
                ],
            ),
            self._section(
                "Players, Instrument & Audio",
                "These controls are in the top-right area of the header.",
                [
                    "Players lets different people keep separate practice progress. Select the active profile before practising; attempts and progress are saved to that player.",
                    "Config controls the Study instrument. Keyboard mode offers 37, 61, 73, and 88 keys. Fretboard mode lets you choose the instrument, string count, fret count, and standard or custom string tuning.",
                    "Audio Input opens Audio Device & Input Setup. System Default follows the input selected by your operating system whenever Bragi opens or restarts audio capture. Select a specific endpoint if you need a particular audio API; Bragi remembers that choice while it remains available.",
                    "The recommended list puts System Default first, then your saved route, and prioritizes ASIO on Windows without selecting it automatically. Show all available inputs to reveal every detected driver/API route. The same interface can appear through more than one API because those routes may differ in latency, channel support, and compatibility.",
                    "Show technical details to inspect the selected route, including its audio API, available channels, and native sample rate. If you change your operating system's default input while Bragi is listening, use Refresh List to reopen audio capture on the new default. For ASIO, choose the required mono input channel or stereo channel pair.",
                    "If the note display does not react while you play, check the selected audio input, its level, and the instrument connection.",
                ],
            ),
        ]

    def _close(self, e: ft.ControlEvent) -> None:
        page = e.page or self.page
        if page is not None:
            if hasattr(page, "close"):
                page.close(self)
            else:
                self.open = False
                page.update()
