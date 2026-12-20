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
                    ft.Icon(
                        ft.Icons.HELP_OUTLINE,
                        color=ft.Colors.CYAN_300,
                        size=24,
                    ),
                    ft.Text("Help", weight=ft.FontWeight.BOLD),
                    ft.VerticalDivider(
                        width=1,
                        color=ft.Colors.with_opacity(0.24, ft.Colors.WHITE),
                    ),
                    ft.Image(
                        src="icons/bragi-icon-64x64.png",
                        width=36,
                        height=36,
                        error_content=ft.Icon(ft.Icons.SPEAKER_GROUP),
                    ),
                    ft.Column(
                        controls=[
                            ft.Text(
                                "BRAGI",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE,
                            ),
                            ft.Text(
                                "Fretboard • Pitch • Ear Training",
                                size=10,
                                color=ft.Colors.GREY_400,
                            ),
                        ],
                        spacing=0,
                        tight=True,
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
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
                "Welcome to Bragi! Choose a page from the top of the window "
                "or from the circles on the Home screen. You can open this "
                "guide whenever you need help.",
                size=14,
                color=ft.Colors.WHITE,
            ),
            self._section(
                "Home",
                "Home is your starting point. The four circles take you to the main tools.",
                [
                    "Select Trainer to practise notes, chords, and scales with your instrument.",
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
                    "Single Note: play the note shown on screen. Bragi checks whether you played the right pitch on the suggested string.",
                    "Strummed Chord: play all the notes of the displayed chord together in one strum.",
                    "Arpeggio Chord: play the notes of the displayed chord one at a time, letting them ring.",
                    "Scale Recognition: play each note Bragi asks for, one after another, to complete the scale.",
                    "Watch Live Detected to see what Bragi hears. Use Skip Target for a new challenge or Hint & Theory for an explanation. "
                    "Change the Auto-Advance Timing if you want Bragi to wait longer before accepting a note.",
                ],
            ),
            self._section(
                "Tuner",
                "Tuner helps you tune one string at a time.",
                [
                    "Choose the instrument and tuning that match the instrument you are holding.",
                    "Play one open string and wait for Bragi to show the note name.",
                    "Watch the needle: move your tuning peg until it is near the centre.",
                    "The cents number shows how far the note is from the correct pitch. A negative number is flat; a positive number is sharp.",
                    "Tune each string, one at a time. Stop playing briefly if the display needs to settle.",
                ],
            ),
            self._section(
                "Audio Input",
                "Choose the device and input channel that actually receive your instrument or microphone signal.",
                [
                    "Guitar or bass connected to an audio interface: select the interface device. With ASIO, choose Mono — Input N for the physical socket your instrument is plugged into.",
                    "USB microphone: select the device named after the microphone. Built-in laptop microphone: select Microphone or Microphone Array.",
                    "ASIO is the interface manufacturer's dedicated driver. WASAPI is the standard Windows audio path. DirectSound, MME, and WDM-KS are alternate driver paths; the same interface may appear under more than one name.",
                    "Avoid Speakers, Headphones, Output, Loopback, and Stereo Mix unless you intentionally route your instrument signal through them.",
                    "For normal instrument input, choose a single Mono channel. Bragi currently analyses the first selected channel; a Stereo pair is not mixed together. Non-ASIO devices also use the first input channel exposed by the driver.",
                    "After selecting an input, play a note and watch the Live Input Test. If it does not respond, try the matching interface entry or check the physical input routing and input level.",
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
                    "Active Recall — answer without multiple-choice buttons. Type the note, interval, chord, chord arpeggio, inversion, or compound interval you hear. Use the answer guide beside the answer box if you need help with the format.",
                    "A question plays automatically when you open the page or choose a new question. Use Replay Audio to hear it again, Submit Answer to check your response, and Next Question whenever you are ready to continue.",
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
                "Header Controls",
                "These labelled controls are in the top-right area of the header.",
                [
                    "Players lets different people keep their own practice progress. Choose your profile before you start.",
                    "Config opens instrument and string configuration. Choose your instrument, tuning, string count, and any custom string notes.",
                    "Audio Input opens the input-device selector and Live Input Test. Choose the microphone or interface input that physically receives your instrument signal.",
                    "Help opens this guide. It explains the main screens, controls, and audio setup.",
                    "If the note display does not react while you play, check the selected Audio Input and its signal level.",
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
