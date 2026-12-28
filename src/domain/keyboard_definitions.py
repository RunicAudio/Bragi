# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Define standard keyboard ranges and their individual notes."""

from dataclasses import dataclass
from enum import IntEnum

from domain.music_theory import MusicTheory


class KeyboardSize(IntEnum):
    """Supported physical keyboard sizes."""

    KEYS_37 = 37
    KEYS_61 = 61
    KEYS_73 = 73
    KEYS_88 = 88


@dataclass(frozen=True, slots=True)
class KeyboardConfiguration:
    """A keyboard's note range, expressed as inclusive MIDI note numbers."""

    key_count: int
    lowest_midi_number: int
    highest_midi_number: int
    name: str

    def __post_init__(self) -> None:
        for field_name, value in (
            ("key_count", self.key_count),
            ("lowest_midi_number", self.lowest_midi_number),
            ("highest_midi_number", self.highest_midi_number),
        ):
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError(f"{field_name} must be an integer.")

        if self.key_count < 1:
            raise ValueError("Keyboard key count must be positive.")
        if not 0 <= self.lowest_midi_number <= self.highest_midi_number <= 127:
            raise ValueError("Keyboard MIDI range must be between 0 and 127.")
        if self.highest_midi_number - self.lowest_midi_number + 1 != self.key_count:
            raise ValueError("MIDI range must contain exactly key_count notes.")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Keyboard name cannot be empty.")

    @property
    def lowest_note_name(self) -> str:
        """Return the name of the lowest key."""
        return MusicTheory.midi_number_to_note_name(self.lowest_midi_number)

    @property
    def highest_note_name(self) -> str:
        """Return the name of the highest key."""
        return MusicTheory.midi_number_to_note_name(self.highest_midi_number)


@dataclass(frozen=True, slots=True)
class KeyboardKey:
    """A single key and its position relative to the white keys."""

    midi_number: int
    note_name: str
    is_black: bool
    white_key_index: int


# Common full-size ranges for the supported keyboard lengths.
KEYBOARD_CONFIGURATIONS: dict[KeyboardSize, KeyboardConfiguration] = {
    KeyboardSize.KEYS_37: KeyboardConfiguration(
        key_count=37,
        lowest_midi_number=36,
        highest_midi_number=72,
        name="37 keys (C2–C5)",
    ),
    KeyboardSize.KEYS_61: KeyboardConfiguration(
        key_count=61,
        lowest_midi_number=36,
        highest_midi_number=96,
        name="61 keys (C2–C7)",
    ),
    KeyboardSize.KEYS_73: KeyboardConfiguration(
        key_count=73,
        lowest_midi_number=28,
        highest_midi_number=100,
        name="73 keys (E1–E7)",
    ),
    KeyboardSize.KEYS_88: KeyboardConfiguration(
        key_count=88,
        lowest_midi_number=21,
        highest_midi_number=108,
        name="88 keys (A0–C8)",
    ),
}

BLACK_KEY_PITCH_CLASSES = frozenset({1, 3, 6, 8, 10})


def get_keyboard_configuration(key_count: int) -> KeyboardConfiguration:
    """Return the standard keyboard configuration for a supported key count."""
    if not isinstance(key_count, int) or isinstance(key_count, bool):
        raise TypeError("Keyboard key count must be an integer.")

    try:
        return KEYBOARD_CONFIGURATIONS[KeyboardSize(key_count)]
    except ValueError as exc:
        supported = ", ".join(str(size.value) for size in KeyboardSize)
        raise ValueError(
            f"Unsupported keyboard size: {key_count}. Choose {supported} keys."
        ) from exc


def get_keyboard_keys(
    configuration: KeyboardConfiguration,
) -> tuple[KeyboardKey, ...]:
    """Build the note and white-key index for every physical key."""
    if not isinstance(configuration, KeyboardConfiguration):
        raise TypeError("configuration must be a KeyboardConfiguration.")

    keys: list[KeyboardKey] = []
    white_key_index = -1

    for midi_number in range(
        configuration.lowest_midi_number,
        configuration.highest_midi_number + 1,
    ):
        pitch_class = midi_number % 12
        is_black = pitch_class in BLACK_KEY_PITCH_CLASSES

        if not is_black:
            white_key_index += 1

        keys.append(
            KeyboardKey(
                midi_number=midi_number,
                note_name=MusicTheory.midi_number_to_note_name(midi_number),
                is_black=is_black,
                white_key_index=white_key_index,
            )
        )

    return tuple(keys)
