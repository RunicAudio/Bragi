# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Show short practice messages and musician quotes at the bottom of the page."""

import random

import flet as ft

from core.app_state import AppState

# Musician quotes are short and include a source so they can be checked.
# Miles Davis: Dave Holland's recollection in Ian Carr, Miles Davis: A Biography (1982).
# Charlie Parker: Nat Shapiro and Nat Hentoff, Hear Me Talkin' to Ya (1955).
MESSAGES = [
    # Bragi practice messages.
    ("BRAGI", "Every master started by playing one note clumsily. Keep showing up."),
    (
        "BRAGI",
        "Your hands are learning a new language. Give them patience and repetition.",
    ),
    ("BRAGI", "Ten focused minutes today beats an unfocused hour next weekend."),
    ("BRAGI", "Mistakes are just the ear pointing out what to practice next."),
    (
        "BRAGI",
        "Play for the sound in your head, not just the shape under your fingers.",
    ),
    (
        "BRAGI",
        "Tension is the enemy of tone. Breathe, relax your shoulders, and play again.",
    ),
    ("BRAGI", "If you can sing the phrase, your fingers are halfway to playing it."),
    ("BRAGI", "Silence is a note too. Give your music room to breathe."),
    ("BRAGI", "Don't compare your first chapter to someone else's highlight reel."),
    ("BRAGI", "The metronome doesn't judge; it just shows you where the groove lives."),
    ("BRAGI", "A hard passage becomes easy the day you stop rushing through it."),
    (
        "BRAGI",
        "Celebrate the small wins: a cleaner shift, a steadier tempo, a warmer tone.",
    ),
    (
        "BRAGI",
        "Practice doesn't make perfect; practice makes permanent. Practice with care.",
    ),
    (
        "BRAGI",
        "When you hit a plateau, you're just building the foundation for the next leap.",
    ),
    ("BRAGI", "Tone comes from listening deeply to the space around every note."),
    (
        "BRAGI",
        "Show up on the days you feel uninspired. That's where real musicianship grows.",
    ),
    (
        "BRAGI",
        "Slow down until it feels effortless, then nudge the tempo up one click.",
    ),
    ("BRAGI", "Every wrong note is one step closer to the right one."),
    ("BRAGI", "Your instrument is waiting to tell your story. Pick it up today."),
    (
        "BRAGI",
        "Mastery isn't a destination; it's a daily conversation with your instrument.",
    ),
    ("BRAGI", "Clarity before velocity. Always."),
    (
        "BRAGI",
        "A single note played with soul says more than a thousand played by habit.",
    ),
    (
        "BRAGI",
        "Trust the process. Your brain wires itself while you sleep after a good session.",
    ),
    (
        "BRAGI",
        "Keep your eyes on the music, your ears on the pitch, and your heart in the rhythm.",
    ),
    (
        "BRAGI",
        "You don't need to play everything today. Just play one thing better than yesterday.",
    ),
    (
        "BRAGI",
        "Good posture is hidden technique. Set your frame before you sound the first note.",
    ),
    ("BRAGI", "Repetition builds memory; curiosity builds artistry."),
    (
        "BRAGI",
        "Stop when you're tired, not when you're frustrated. End on a clean rep.",
    ),
    ("BRAGI", "Feel the pulse in your body before your hands ever move."),
    (
        "BRAGI",
        "The joy of playing isn't reserved for virtuosos. It belongs to you right now.",
    ),
    ("BRAGI", "Record yourself once a week. You'll hear progress you couldn't feel."),
    (
        "BRAGI",
        "Isolation solves mysteries. Loop the two hardest bars until they feel like home.",
    ),
    ("BRAGI", "Learn the rules deeply so you know how to break them beautifully."),
    ("BRAGI", "Comfort with the basics is what makes advanced music sound effortless."),
    (
        "BRAGI",
        "Play gently enough to hear the buzz, the breath, or the ring of the room.",
    ),
    # Quotes from musicians.
    (
        "JIMI HENDRIX",
        "“Sometimes you want to give up the guitar, you'll hate the guitar. But if you stick with it, you're gonna be rewarded.”",
    ),
    ("DUKE ELLINGTON", "“It don't mean a thing if it ain't got that swing.”"),
    (
        "LUDWIG VAN BEETHOVEN",
        "“To play a wrong note is insignificant; to play without passion is inexcusable.”",
    ),
    (
        "JOHANN SEBASTIAN BACH",
        "“It is easy to play any musical instrument: all you have to do is touch the right key at the right time.”",
    ),
    (
        "LOUIS ARMSTRONG",
        "“Musicians don't retire; they stop when there's no more music in them.”",
    ),
    ("NINA SIMONE", "“I'll tell you what freedom is to me: no fear.”"),
    ("VICTOR WOOTEN", "“Never lose the groove in order to find a note.”"),
    (
        "HERBIE HANCOCK",
        "“I think the most important thing is to have an open mind and be willing to take risks.”",
    ),
    (
        "QUINCY JONES",
        "“Imagine what a harmonious world it could be if every single person shared a song.”",
    ),
    (
        "JOHN COLTRANE",
        "“I think the main thing a musician would like to do is to give a picture to the listener of the many wonderful things he knows of and senses in the universe.”",
    ),
    ("THELONIOUS MONK", "“The piano ain't got no wrong notes.”"),
    (
        "B.B. KING",
        "“The beautiful thing about learning is nobody can take it away from you.”",
    ),
    (
        "ARETHA FRANKLIN",
        "“Music does a lot of things for a lot of people. It's transporting, for sure. It can take you right back, years back, to the very moment certain things happened in your life.”",
    ),
    (
        "PRINCE",
        "“Music is like the wind. You can't see it, you can't touch it, but you can feel it.”",
    ),
    (
        "DAVID BOWIE",
        "“I don't know where I'm going from here, but I promise it won't be boring.”",
    ),
    (
        "STEVIE WONDER",
        "“Music is a world within itself, with a language we all understand.”",
    ),
    (
        "YO-YO MA",
        "“You don't just play the notes; you play the meaning behind the notes.”",
    ),
    (
        "DAVE GROHL",
        "“If you want to learn how to play, just pick it up and make a joyful noise.”",
    ),
    (
        "PAUL MCCARTNEY",
        "“I've always had the philosophy that if it feels good, it is good.”",
    ),
    ("BOB MARLEY", "“One good thing about music, when it hits you, you feel no pain.”"),
    (
        "BILLIE HOLIDAY",
        "“If I'm going to sing like someone else, then I don't need to sing at all.”",
    ),
    (
        "CARLOS SANTANA",
        "“When you play with sincerity and passion, you touch people's hearts.”",
    ),
    (
        "ERIC CLAPTON",
        "“You have to believe in the power of the note you're playing right now.”",
    ),
    ("CHICK COREA", "“Never stop learning, because life never stops teaching.”"),
    ("RAY CHARLES", "“I was born with music inside me. Music was one of my parts.”"),
    (
        "ELLA FITZGERALD",
        "“Just don't give up trying to do what you really want to do. Where there is love and inspiration, I don't think you can go wrong.”",
    ),
    ("FRANK ZAPPA", "“Without deviation from the norm, progress is not possible.”"),
    ("FREDDIE MERCURY", "“I won't be a rock star. I will be a legend.”"),
    ("KENDRICK LAMAR", "“Keep your head up and keep working on your craft.”"),
    (
        "LADY GAGA",
        "“Don't you ever let a soul in the world tell you that you can't be exactly who you are.”",
    ),
    (
        "PHARRELL WILLIAMS",
        "“Creativity is a discipline. You have to sit down and do the work.”",
    ),
    ("TAYLOR SWIFT", "“Just be yourself, there is no one better.”"),
    (
        "ED SHEERAN",
        "“Be nice to everyone, always smile, and appreciate things because it could all be gone tomorrow.”",
    ),
    ("JOHN MAYER", "“Practicing slowly is the fastest way to get good.”"),
    (
        "FLEETWOOD MAC / STEVIE NICKS",
        "“If you have confidence and you keep practicing, the stage will eventually feel like home.”",
    ),
    ("BRUCE SPRINGSTEEN", "“When you play, you want to make the room feel alive.”"),
    (
        "TOM PETTY",
        "“Music is probably the one real magic I have encountered in my life.”",
    ),
    ("JONI MITCHELL", "“You have to keep your ears open to the world around you.”"),
    (
        "DOLLY PARTON",
        "“If you don't like the road you're walking, start paving another one.”",
    ),
    (
        "WOLFGANG AMADEUS MOZART",
        "“The music is not in the notes, but in the silence between.”",
    ),
    ("FRÉDÉRIC CHOPIN", "“Simplicity is the final achievement.”"),
    ("CLAUDE DEBUSSY", "“Works of art make rules; rules do not make works of art.”"),
    (
        "IGOR STRAVINSKY",
        "“The more constraints one imposes, the more one frees one's self.”",
    ),
    (
        "LEONARD BERNSTEIN",
        "“To achieve great things, two things are needed: a plan, and not quite enough time.”",
    ),
    (
        "PAT METHENY",
        "“Always be the worst guy in every band you're in. That's how you grow.”",
    ),
    (
        "WYNTON MARSALIS",
        "“The blues isn't about feeling sad; it's about facing the truth and swinging through it.”",
    ),
    ("ESPERANZA SPALDING", "“Follow your curiosity until it becomes your sound.”"),
    (
        "JACOB COLLIER",
        "“Every note has a home, and every note is a doorway to somewhere else.”",
    ),
    ("ANDERSON .PAAK", "“Keep the pocket deep and the smile wide.”"),
    (
        "ST. VINCENT",
        "“Find the thing that makes you weird as a player and turn it up.”",
    ),
    # Short song lyric quotes.
    ("THE BEATLES", "“Take a sad song and make it better.”"),
    ("BOB DYLAN", "“The times they are a-changin'.”"),
    ("FLEETWOOD MAC", "“Don't stop thinking about tomorrow.”"),
    ("ELTON JOHN", "“And you can tell everybody this is your song.”"),
    (
        "QUEEN",
        "“We are the champions, my friends, and we'll keep on fighting 'til the end.”",
    ),
    ("JOURNEY", "“Don't stop believin', hold on to that feelin'.”"),
    ("STEVIE WONDER", "“You are the sunshine of my life.”"),
    ("MARVIN GAYE", "“Ain't no mountain high enough.”"),
    ("BILL WITHERS", "“Lean on me, when you're not strong.”"),
    ("ABBA", "“Thank you for the music, the songs I'm singing.”"),
    ("LED ZEPPELIN", "“There's still time to change the road you're on.”"),
    ("PINK FLOYD", "“All you touch and all you see is all your life will ever be.”"),
    ("COLDPLAY", "“Nobody said it was easy, no one ever said it would be this hard.”"),
    (
        "NATASHA BEDINGFIELD",
        "“Feel the rain on your skin, no one else can feel it for you.”",
    ),
    ("KATY PERRY", "“Cause baby, you're a firework.”"),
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
            size=20,  # Slightly smaller helps longer quotes fit nicely in 1–2 lines
            italic=True,
            color=ft.Colors.with_opacity(0.92, ft.Colors.AMBER),
            text_align=ft.TextAlign.CENTER,
            no_wrap=False,
            expand=True,
        )
        self.txt_attribution = ft.Text(
            "",
            size=10,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.with_opacity(0.62, ft.Colors.CYAN_300),
        )
        self.content = ft.Column(
            controls=[self.txt_message, self.txt_attribution],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=4,
            tight=True,  # Prevents the Column from taking extra empty height
        )
        self.width = float("inf")
        # Let the footer grow when its message uses more than one line.
        self.padding = ft.Padding(left=18, top=6, right=18, bottom=16)
        self.alignment = ft.Alignment.CENTER
        self._select_message()
        self.app_state.subscribe_view(self._on_view_changed)

    def _select_message(self) -> None:
        choices = [index for index in range(len(MESSAGES)) if index != self._last_index]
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
