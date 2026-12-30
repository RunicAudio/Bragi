# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Tests for optional vocal analysis integration in the shared audio engine."""

from unittest.mock import MagicMock

import numpy as np
import pytest

from domain.pitch_data import LivePitch
from dsp.audio_engine import AudioEngine


@pytest.fixture
def audio_engine(monkeypatch):
    fake_state = MagicMock()
    fake_db = MagicMock()
    fake_db.get_setting.return_value = None

    devices = [
        {
            "name": "Test Input",
            "max_input_channels": 1,
            "default_samplerate": 48000,
            "hostapi": 0,
        }
    ]
    monkeypatch.setattr(
        "dsp.audio_engine.AppState.get_instance",
        lambda: fake_state,
    )
    monkeypatch.setattr(
        "dsp.audio_engine.DatabaseManager.get_instance",
        lambda: fake_db,
    )
    monkeypatch.setattr(
        "dsp.audio_engine.sd.query_devices",
        lambda *args, **kwargs: devices if not args else devices[args[0]],
    )
    monkeypatch.setattr(
        "dsp.audio_engine.sd.query_hostapis",
        lambda: [{"name": "Test API"}],
    )
    monkeypatch.setattr("dsp.audio_engine.sd.default.device", [0, -1])

    engine = AudioEngine(settings_port=fake_db, live_pitch_publisher=fake_state.update_live_pitch)
    yield engine
    engine.stop()


class TestVocalAnalysisIntegration:
    def test_vocal_listener_receives_shared_pcm_from_dsp_worker(
        self, audio_engine, monkeypatch
    ):
        from domain.vocal_analysis_data import VocalPitchAnalysis

        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=LivePitch()),
        )
        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )
        analysis = VocalPitchAnalysis(
            frequency=220.0,
            midi_number=57,
            note_name="A",
            confidence=0.99,
            is_voiced=True,
        )
        analyze = MagicMock(return_value=analysis)
        monkeypatch.setattr(audio_engine.vocal_analyzer, "analyze_frame", analyze)
        listener = MagicMock()
        audio_engine.set_vocal_analysis_listener(listener)

        for _ in range(4):
            audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._dsp_stop_event.set()
        audio_engine._process_audio_queue()

        analyze.assert_called_once()
        pcm_frame = analyze.call_args.args[0]
        assert pcm_frame.shape == (4096,)
        assert np.all(np.isfinite(pcm_frame))
        assert np.all(pcm_frame == 1.0)
        assert isinstance(analyze.call_args.kwargs["timestamp"], float)
        listener.assert_called_once_with(analysis)

    def test_vocal_analysis_is_disabled_without_listener(
        self, audio_engine, monkeypatch
    ):
        monkeypatch.setattr(
            audio_engine.pitch_tracker,
            "process_frame",
            MagicMock(return_value=LivePitch()),
        )
        monkeypatch.setattr(
            audio_engine.chroma_analyzer,
            "process_frame",
            MagicMock(return_value=(set(), np.zeros(12))),
        )
        analyze = MagicMock()
        monkeypatch.setattr(audio_engine.vocal_analyzer, "analyze_frame", analyze)

        audio_engine._audio_queue.put_nowait(np.ones(2048, dtype=np.float32))
        audio_engine._dsp_stop_event.set()
        audio_engine._process_audio_queue()

        analyze.assert_not_called()

    def test_vocal_listener_can_be_disabled_and_resets_history(self, audio_engine):
        audio_engine.vocal_analyzer.reset = MagicMock()
        listener = MagicMock()

        audio_engine.set_vocal_analysis_listener(listener)
        audio_engine.set_vocal_analysis_listener(None)

        assert audio_engine._get_vocal_analysis_listener() is None
        assert audio_engine.vocal_analyzer.reset.call_count == 2

    def test_invalid_vocal_listener_is_rejected(self, audio_engine):
        with pytest.raises(TypeError, match="listener must be callable or None"):
            audio_engine.set_vocal_analysis_listener("not callable")
