# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Resolve physical input selections into host-specific stream configurations."""

from __future__ import annotations

from typing import Any


def build_input_stream_configuration(
    sounddevice: Any,
    host_api_name: str,
    selected_channels: tuple[int, ...] | list[int],
) -> tuple[int, Any | None, tuple[int, ...], str]:
    """Return stream width, host settings, callback columns, and route strategy."""
    channels = tuple(selected_channels)
    if len(channels) not in (1, 2):
        raise ValueError("Select one or two input channels.")
    if any(channel < 0 for channel in channels) or len(set(channels)) != len(channels):
        raise ValueError("Input channel selections must be distinct and non-negative.")

    normalized_api = host_api_name.casefold()
    if normalized_api == "asio":
        settings = sounddevice.AsioSettings(channel_selectors=list(channels))
        return len(channels), settings, tuple(range(len(channels))), "native-asio"
    if normalized_api in {"core audio", "coreaudio"}:
        settings = sounddevice.CoreAudioSettings(channel_map=list(channels))
        return len(channels), settings, tuple(range(len(channels))), "native-coreaudio"
    return max(channels) + 1, None, channels, "software-channel-extraction"
