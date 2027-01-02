# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.
"""Tests for the backend-neutral DSP adapter layer."""

import numpy as np
import pytest

from dsp.adapters import DefaultDSPAdapterFactory
from dsp.adapters.native import (
    NativePitchClassAnalyzerAdapter,
    NativePitchDetectorAdapter,
    NativeSynthesizerAdapter,
    NativeVocalAnalyzerAdapter,
)


@pytest.fixture
def factory() -> DefaultDSPAdapterFactory:
    return DefaultDSPAdapterFactory()


def test_default_factory_creates_native_adapters(factory):
    assert isinstance(factory.create_pitch_detector(48000), NativePitchDetectorAdapter)
    assert isinstance(
        factory.create_pitch_class_analyzer(48000),
        NativePitchClassAnalyzerAdapter,
    )
    assert isinstance(factory.create_vocal_analyzer(48000), NativeVocalAnalyzerAdapter)
    assert isinstance(factory.create_synthesizer(48000), NativeSynthesizerAdapter)


def test_pitch_detector_adapter_delegates_sample_rate_and_pitch_processing(factory):
    detector = factory.create_pitch_detector(48000)
    time_axis = np.arange(4096, dtype=np.float64) / 48000
    signal = (0.5 * np.sin(2 * np.pi * 440.0 * time_axis)).astype(np.float32)

    result = detector.process_frame(signal)

    assert detector.sample_rate == 48000
    assert not result.is_silent
    assert result.frequency == pytest.approx(440.0, rel=0.03)
    detector.set_sample_rate(44100)


def test_pitch_class_adapter_delegates_processing_and_sample_rate(factory):
    analyzer = factory.create_pitch_class_analyzer(48000)
    signal = np.zeros(4096, dtype=np.float32)

    active_pitch_classes, chroma = analyzer.process_frame(signal)

    assert active_pitch_classes == set()
    assert chroma.shape == (12,)
    analyzer.sample_rate = 44100
    assert analyzer.sample_rate == 44100
    analyzer.clear()


def test_vocal_adapter_delegates_analysis_reset_and_sample_rate(factory):
    analyzer = factory.create_vocal_analyzer(48000)
    signal = np.zeros(4096, dtype=np.float32)

    result = analyzer.analyze_frame(signal, timestamp=1.0)

    assert not result.is_voiced
    analyzer.sample_rate = 44100
    assert analyzer.sample_rate == 44100
    analyzer.reset()


def test_synthesizer_adapter_preserves_rendered_pcm_contract(factory):
    synthesizer = factory.create_synthesizer(8000)

    audio = synthesizer.render_notes([60, 64, 67], 0.25)

    assert audio.dtype == np.float32
    assert audio.ndim == 1
    assert audio.size == 2000
    assert np.all(np.isfinite(audio))
