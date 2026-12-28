# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Validated, backend-independent audio input configuration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True, slots=True)
class AudioInputConfig:
    """One mono input or an explicitly selected pair of physical inputs."""

    channels: tuple[int, ...] = (0,)

    def __post_init__(self) -> None:
        normalized = tuple(self.channels)
        if len(normalized) not in (1, 2):
            raise ValueError("Audio input must select one or two channels.")
        if any(
            isinstance(channel, bool) or not isinstance(channel, int)
            for channel in normalized
        ):
            raise TypeError("Audio channel indices must be integers.")
        if any(channel < 0 for channel in normalized):
            raise ValueError("Audio channel indices cannot be negative.")
        if len(set(normalized)) != len(normalized):
            raise ValueError("Audio channel selections must be distinct.")
        object.__setattr__(self, "channels", normalized)

    @property
    def is_stereo(self) -> bool:
        return len(self.channels) == 2

    @property
    def required_capture_channels(self) -> int:
        return max(self.channels) + 1

    def validate_for_device(self, max_input_channels: int) -> None:
        if max_input_channels < 1:
            raise ValueError("The selected device has no input channels.")
        if any(channel >= max_input_channels for channel in self.channels):
            raise ValueError(
                "Selected input channel is unavailable. "
                f"Device reports {max_input_channels} input channel(s)."
            )

    def serialize(self) -> str:
        return ",".join(str(channel) for channel in self.channels)

    @classmethod
    def parse(cls, value: str | None) -> AudioInputConfig | None:
        if value is None or not value.strip():
            return None
        try:
            return cls(channels=tuple(int(item.strip()) for item in value.split(",")))
        except (TypeError, ValueError):
            return None

    @classmethod
    def from_channels(cls, channels: Iterable[int]) -> AudioInputConfig:
        return cls(channels=tuple(channels))
