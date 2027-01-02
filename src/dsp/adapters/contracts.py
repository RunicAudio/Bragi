# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.
"""Backend-neutral contracts for Bragi's audio-analysis and synthesis adapters."""

from typing import Protocol

import numpy as np

from domain.pitch_data import LivePitch
from domain.vocal_analysis_data import VocalPitchAnalysis


class PitchDetector(Protocol):
    """Estimate the principal pitch from one mono PCM frame."""

    @property
    def sample_rate(self) -> int: ...

    def process_frame(self, signal: np.ndarray) -> LivePitch: ...

    def set_sample_rate(self, sample_rate: int) -> None: ...


class PitchClassAnalyzer(Protocol):
    """Estimate active pitch classes from one mono PCM frame."""

    sample_rate: int

    def process_frame(self, signal: np.ndarray) -> tuple[set[int], np.ndarray]: ...

    def clear(self) -> None: ...


class VocalAnalyzer(Protocol):
    """Estimate vocal pitch and temporal performance characteristics."""

    sample_rate: int

    def analyze_frame(
        self,
        signal: np.ndarray,
        timestamp: float | None = None,
    ) -> VocalPitchAnalysis: ...

    def reset(self) -> None: ...


class Synthesizer(Protocol):
    """Render one or more MIDI notes into a mono float32 PCM buffer."""

    def render_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float,
        level: float = 0.70,
        velocity: int = 96,
    ) -> np.ndarray: ...


class DSPAdapterFactory(Protocol):
    """Construct the DSP backends required by Bragi."""

    def create_pitch_detector(self, sample_rate: int) -> PitchDetector: ...

    def create_pitch_class_analyzer(self, sample_rate: int) -> PitchClassAnalyzer: ...

    def create_vocal_analyzer(self, sample_rate: int) -> VocalAnalyzer: ...

    def create_synthesizer(self, sample_rate: int) -> Synthesizer: ...
