"""
Subtle motivational footer shared across Bragi views.
"""

import random

import flet as ft

from core.app_state import AppState


# Musician quotations are kept short and include traceable source notes.
# Miles Davis: Dave Holland's recollection in Ian Carr, Miles Davis: A Biography (1982).
# Charlie Parker: Nat Shapiro and Nat Hentoff, Hear Me Talkin' to Ya (1955).
MESSAGES = [
    ("BRAGI", "Small, deliberate improvements compound. Make today's repetitions count."),
    ("BRAGI", "Play slowly enough to hear every note clearly; speed follows control."),
    ("BRAGI", "A clean phrase with intention is worth more than a rushed run."),
    ("BRAGI", "Listen first. Then play with purpose."),
    ("BRAGI", "Build consistency one focused repetition at a time."),
    ("BRAGI", "Make the instrument feel familiar in every key and every position."),
    ("BRAGI", "Technique serves the music. Keep both developing."),
    ("MILES DAVIS", "“Don't play what's there, play what's not there.”"),
    ("CHARLIE PARKER", "“Music is your own experience, your thoughts, your wisdom.”"),
]


class MotivationalFooter(ft.Container):
    """Displays one stable message per view visit, avoiding immediate repeats."""

    def __init__(self) -> None:
        super().__init__()
        self.app_state = AppState.get_instance()
        self._last_view = self.app_state.current_view
        self._last_index = None
        self.txt_message = ft.Text(
            "",
            size=12,
            italic=True,
            color=ft.Colors.with_opacity(0.72, ft.Colors.WHITE),
            text_align=ft.TextAlign.CENTER,
            max_lines=1,
            expand=True,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.txt_attribution = ft.Text(
            "",
            size=10,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.with_opacity(0.62, ft.Colors.CYAN_300),
        )
        self.content = ft.Row(
            controls=[self.txt_message, self.txt_attribution],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )
        self.width = float("inf")
        self.height = 38
        self.padding = ft.Padding.symmetric(horizontal=18, vertical=4)
        self.alignment = ft.Alignment.CENTER
        self._select_message()
        self.app_state.subscribe_view(self._on_view_changed)

    def _select_message(self) -> None:
        choices = [
            index for index in range(len(MESSAGES))
            if index != self._last_index
        ]
        self._last_index = random.choice(choices)
        attribution, message = MESSAGES[self._last_index]
        self.txt_message.value = message
        self.txt_attribution.value = f"— {attribution}"

    def _on_view_changed(self) -> None:
        current_view = self.app_state.current_view
        if current_view == self._last_view:
            return

        self._last_view = current_view
        self._select_message()

        if self.page is not None:
            try:
                self.update()
            except Exception:
                pass
