# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Low-cost routing of captured multichannel blocks into Bragi's mono DSP path."""

from __future__ import annotations

import numpy as np


def route_input_channels(
    input_block: np.ndarray,
    callback_channel_indices: tuple[int, ...] | list[int],
) -> np.ndarray:
    """Return an owned mono float32 block from one channel or a selected pair.

    Native-mapped backends return compact columns. Other backends return a
    prefix of physical channels, so their original selected indices are used.
    A pair is averaged; phase cancellation is not automatically corrected.
    """
    channels = tuple(callback_channel_indices)
    if len(channels) not in (1, 2):
        raise ValueError("Routing requires one or two callback channel indices.")
    if any(
        isinstance(channel, bool) or not isinstance(channel, int) or channel < 0
        for channel in channels
    ):
        raise ValueError("Callback channel indices must be non-negative integers.")

    block = np.asarray(input_block)
    if block.ndim == 1:
        if channels != (0,):
            raise ValueError("A one-dimensional input block only contains channel 0.")
        return np.asarray(block, dtype=np.float32).copy()
    if block.ndim != 2:
        raise ValueError("Captured audio must be a one- or two-dimensional array.")
    if any(channel >= block.shape[1] for channel in channels):
        raise ValueError(
            "The audio callback did not provide every selected input channel."
        )
    if len(channels) == 1:
        return np.asarray(block[:, channels[0]], dtype=np.float32).copy()
    return np.mean(block[:, channels], axis=1, dtype=np.float32)
