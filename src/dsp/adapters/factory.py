# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.
"""Default adapter factory for Bragi's built-in DSP implementations."""

from dsp.adapters.contracts import (
    PitchClassAnalyzer,
    PitchDetector,
    Synthesizer,
    VocalAnalyzer,
)
from dsp.adapters.native import (
    NativePitchClassAnalyzerAdapter,
    NativePitchDetectorAdapter,
    NativeSynthesizerAdapter,
    NativeVocalAnalyzerAdapter,
)


class DefaultDSPAdapterFactory:
    """Create adapters backed by Bragi's current native DSP implementations."""

    def create_pitch_detector(self, sample_rate: int) -> PitchDetector:
        return NativePitchDetectorAdapter(sample_rate)

    def create_pitch_class_analyzer(self, sample_rate: int) -> PitchClassAnalyzer:
        return NativePitchClassAnalyzerAdapter(sample_rate)

    def create_vocal_analyzer(self, sample_rate: int) -> VocalAnalyzer:
        return NativeVocalAnalyzerAdapter(sample_rate)

    def create_synthesizer(self, sample_rate: int) -> Synthesizer:
        return NativeSynthesizerAdapter(sample_rate)
