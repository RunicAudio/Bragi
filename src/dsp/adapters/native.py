# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.
"""Adapters exposing Bragi's existing DSP implementations through stable contracts."""

import numpy as np

from domain.pitch_data import LivePitch
from domain.vocal_analysis_data import VocalPitchAnalysis
from dsp.chromagram import ChromagramAnalyzer
from dsp.pitch_tracker import PitchTracker
from dsp.rhodes_synth import RhodesSynthesizer
from dsp.vocal_analysis import VocalPitchAnalyzer


class NativePitchDetectorAdapter:
    """Adapt Bragi's existing autocorrelation tracker to the pitch contract."""

    def __init__(self, sample_rate: int) -> None:
        self._implementation = PitchTracker(sample_rate=sample_rate)

    @property
    def sample_rate(self) -> int:
        return self._implementation.sample_rate

    def process_frame(self, signal: np.ndarray) -> LivePitch:
        return self._implementation.process_frame(signal)

    def set_sample_rate(self, sample_rate: int) -> None:
        self._implementation.set_sample_rate(sample_rate)


class NativePitchClassAnalyzerAdapter:
    """Adapt Bragi's existing FFT chromagram to the pitch-class contract."""

    def __init__(self, sample_rate: int) -> None:
        self._implementation = ChromagramAnalyzer(sample_rate=sample_rate)

    @property
    def sample_rate(self) -> int:
        return self._implementation.sample_rate

    @sample_rate.setter
    def sample_rate(self, value: int) -> None:
        self._implementation.sample_rate = value

    def process_frame(self, signal: np.ndarray) -> tuple[set[int], np.ndarray]:
        return self._implementation.process_frame(signal)

    def clear(self) -> None:
        self._implementation.clear()


class NativeVocalAnalyzerAdapter:
    """Adapt Bragi's existing YIN vocal analyzer to the vocal contract."""

    def __init__(self, sample_rate: int) -> None:
        self._implementation = VocalPitchAnalyzer(sample_rate=sample_rate)

    @property
    def sample_rate(self) -> int:
        return self._implementation.sample_rate

    @sample_rate.setter
    def sample_rate(self, value: int) -> None:
        self._implementation.sample_rate = value

    def analyze_frame(
        self,
        signal: np.ndarray,
        timestamp: float | None = None,
    ) -> VocalPitchAnalysis:
        return self._implementation.analyze_frame(signal, timestamp=timestamp)

    def reset(self) -> None:
        self._implementation.reset()


class NativeSynthesizerAdapter:
    """Adapt Bragi's existing Rhodes renderer to the synthesizer contract."""

    def __init__(self, sample_rate: int) -> None:
        self._implementation = RhodesSynthesizer(sample_rate=sample_rate)

    def render_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float,
        level: float = 0.70,
        velocity: int = 96,
    ) -> np.ndarray:
        return self._implementation.render_notes(
            midi_numbers,
            duration_sec,
            level=level,
            velocity=velocity,
        )
