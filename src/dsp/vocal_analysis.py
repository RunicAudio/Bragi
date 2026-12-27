# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Analyze vocal fundamentals and temporal pitch behavior independently of capture."""

from collections import deque
from dataclasses import dataclass
import math
import time

import numpy as np

from domain.music_theory import MusicTheory


@dataclass(frozen=True)
class VocalPitchAnalysis:
    """One vocal analysis frame and its recent temporal measurements."""

    frequency: float = 0.0
    midi_number: int = -1
    note_name: str = "--"
    cents_deviation: float = 0.0
    confidence: float = 0.0
    rms_level: float = 0.0
    is_voiced: bool = False
    pitch_stability_cents: float = 0.0
    vibrato_rate_hz: float = 0.0
    vibrato_extent_cents: float = 0.0


class VocalPitchAnalyzer:
    """Estimate a vocal fundamental using YIN and track pitch behavior over time.

    This class processes supplied PCM frames only. It does not open a device,
    own an audio stream, or decide whether an exercise has been passed.
    """

    def __init__(
        self,
        sample_rate: int = 48000,
        min_frequency: float = 65.0,
        max_frequency: float = 1100.0,
        rms_threshold: float = 0.0005,
        confidence_threshold: float = 0.75,
        history_seconds: float = 2.0,
    ) -> None:
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, int)
            or sample_rate <= 0
        ):
            raise ValueError("sample_rate must be a positive integer.")
        if (
            not math.isfinite(min_frequency)
            or not math.isfinite(max_frequency)
            or min_frequency <= 0
            or max_frequency <= min_frequency
            or max_frequency >= sample_rate / 2
        ):
            raise ValueError("Frequency limits must be positive and below Nyquist.")
        if not math.isfinite(rms_threshold) or rms_threshold < 0:
            raise ValueError("rms_threshold must be a finite non-negative number.")
        if (
            not math.isfinite(confidence_threshold)
            or not 0.0 < confidence_threshold < 1.0
        ):
            raise ValueError("confidence_threshold must be between 0 and 1.")
        if not math.isfinite(history_seconds) or history_seconds <= 0:
            raise ValueError("history_seconds must be positive and finite.")

        self.sample_rate = sample_rate
        self.min_frequency = float(min_frequency)
        self.max_frequency = float(max_frequency)
        self.rms_threshold = float(rms_threshold)
        self.confidence_threshold = float(confidence_threshold)
        self.history_seconds = float(history_seconds)
        self._history: deque[tuple[float, float]] = deque()

    def reset(self) -> None:
        """Clear temporal measurements, for example after changing exercises."""
        self._history.clear()

    def analyze_frame(
        self,
        signal: np.ndarray,
        timestamp: float | None = None,
    ) -> VocalPitchAnalysis:
        """Analyze one mono PCM frame and update temporal measurements."""
        samples = np.asarray(signal, dtype=np.float64)
        if samples.ndim != 1:
            raise ValueError("Vocal analysis expects a one-dimensional mono frame.")
        if samples.size == 0:
            return VocalPitchAnalysis()
        if not np.all(np.isfinite(samples)):
            raise ValueError("Audio frame must contain only finite samples.")

        centered = samples - np.mean(samples)
        rms = float(np.sqrt(np.mean(centered * centered)))
        if rms < self.rms_threshold:
            return VocalPitchAnalysis(rms_level=rms)

        frequency, confidence = self._estimate_fundamental(centered)
        if frequency <= 0 or confidence < self.confidence_threshold:
            return VocalPitchAnalysis(
                confidence=confidence,
                rms_level=rms,
            )

        note_name, _pitch_class, cents = MusicTheory.frequency_to_note_info(
            frequency
        )
        midi_number = MusicTheory.frequency_to_midi_number(frequency)
        if midi_number is None:
            return VocalPitchAnalysis(
                confidence=confidence,
                rms_level=rms,
            )

        now = time.monotonic() if timestamp is None else float(timestamp)
        if not math.isfinite(now):
            raise ValueError("timestamp must be finite.")
        if self._history and now <= self._history[-1][0]:
            self._history.clear()

        self._history.append((now, float(midi_number * 100 + cents)))
        cutoff = now - self.history_seconds
        while self._history and self._history[0][0] < cutoff:
            self._history.popleft()

        stability, vibrato_rate, vibrato_extent = self._measure_pitch_behavior()
        return VocalPitchAnalysis(
            frequency=float(frequency),
            midi_number=int(midi_number),
            note_name=note_name,
            cents_deviation=float(cents),
            confidence=float(confidence),
            rms_level=rms,
            is_voiced=True,
            pitch_stability_cents=stability,
            vibrato_rate_hz=vibrato_rate,
            vibrato_extent_cents=vibrato_extent,
        )

    def _estimate_fundamental(self, signal: np.ndarray) -> tuple[float, float]:
        """Return a YIN-style fundamental estimate and periodicity confidence."""
        sample_count = signal.size
        min_lag = max(2, int(self.sample_rate / self.max_frequency))
        max_lag = min(
            sample_count - 2,
            int(math.ceil(self.sample_rate / self.min_frequency)),
        )
        if max_lag <= min_lag or sample_count < 2 * min_lag:
            return 0.0, 0.0

        fft_size = 1 << (2 * sample_count - 1).bit_length()
        spectrum = np.fft.rfft(signal, n=fft_size)
        autocorrelation = np.fft.irfft(
            spectrum * np.conjugate(spectrum),
            n=fft_size,
        )[: max_lag + 1]

        squared = signal * signal
        cumulative = np.concatenate(([0.0], np.cumsum(squared)))
        lags = np.arange(max_lag + 1)
        left_energy = cumulative[sample_count - lags]
        right_energy = cumulative[sample_count] - cumulative[lags]
        difference = np.maximum(
            0.0,
            left_energy + right_energy - 2.0 * autocorrelation,
        )

        cumulative_difference = np.cumsum(difference[1:])
        normalized = np.ones(max_lag + 1, dtype=np.float64)
        valid_lags = np.arange(1, max_lag + 1)
        normalized[1:] = (
            difference[1:] * valid_lags
            / np.maximum(cumulative_difference, np.finfo(float).eps)
        )

        search = normalized[min_lag : max_lag + 1]
        below_threshold = np.flatnonzero(search < 0.15)
        if below_threshold.size:
            lag = int(below_threshold[0] + min_lag)
            while lag < max_lag and normalized[lag + 1] < normalized[lag]:
                lag += 1
        else:
            lag = int(np.argmin(search) + min_lag)

        refined_lag = float(lag)
        if 1 <= lag < max_lag:
            left, center, right = normalized[lag - 1 : lag + 2]
            denominator = left - 2.0 * center + right
            if abs(denominator) > 1e-12:
                refined_lag += 0.5 * (left - right) / denominator

        if refined_lag <= 0:
            return 0.0, 0.0

        frequency = self.sample_rate / refined_lag
        if not self.min_frequency <= frequency <= self.max_frequency:
            return 0.0, 0.0

        confidence = float(np.clip(1.0 - normalized[lag], 0.0, 1.0))
        return float(frequency), confidence

    def _measure_pitch_behavior(self) -> tuple[float, float, float]:
        """Estimate detrended stability and intentional-rate pitch modulation."""
        if len(self._history) < 12:
            return 0.0, 0.0, 0.0

        times = np.asarray([item[0] for item in self._history], dtype=np.float64)
        pitches = np.asarray([item[1] for item in self._history], dtype=np.float64)
        intervals = np.diff(times)
        interval = float(np.median(intervals))
        if interval <= 0:
            return 0.0, 0.0, 0.0

        sample_rate = 1.0 / interval
        if sample_rate < 18.0:
            return float(np.std(pitches)), 0.0, 0.0

        relative_times = times - times[0]
        trend = np.polyval(np.polyfit(relative_times, pitches, 1), relative_times)
        detrended = pitches - trend
        window = np.hanning(len(detrended))
        spectrum = np.abs(np.fft.rfft(detrended * window))
        frequencies = np.fft.rfftfreq(len(detrended), d=interval)
        band = np.flatnonzero((frequencies >= 3.0) & (frequencies <= 8.0))

        vibrato_rate = 0.0
        vibrato_extent = 0.0
        residual = detrended
        if band.size:
            peak = int(band[np.argmax(spectrum[band])])
            candidate_rate = float(frequencies[peak])
            coherent_gain = max(float(np.sum(window)), 1e-12)
            candidate_extent = float(2.0 * spectrum[peak] / coherent_gain)
            if candidate_extent >= 3.0:
                vibrato_rate = candidate_rate
                vibrato_extent = candidate_extent
                angle = 2.0 * np.pi * candidate_rate * relative_times
                design = np.column_stack(
                    (np.sin(angle), np.cos(angle), np.ones_like(angle))
                )
                coefficients, *_ = np.linalg.lstsq(design, detrended, rcond=None)
                residual = detrended - design @ coefficients

        stability = float(np.sqrt(np.mean(residual * residual)))
        return stability, vibrato_rate, vibrato_extent
