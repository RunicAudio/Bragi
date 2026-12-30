# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Find the main note being played and measure its pitch."""

import math

import numpy as np

from domain.pitch_data import LivePitch
from domain.music_theory import CHROMATIC_SHARPS, MusicTheory

A440_HZ = 440.0
NOTE_NAMES_12 = CHROMATIC_SHARPS

# Stricter general tuning-status indicator; Trainer target matching separately
# allows ±12 cents to accommodate small live-performance/detection variation.
IN_TUNE_TOLERANCE_CENTS = 10.0


class PitchTracker:
    """Monophonic pitch tracker calculating real-time frequency and cents offset."""

    def __init__(
        self,
        sample_rate: int = 48000,
        min_freq: float = 27.0,
        max_freq: float = 1318.51,  # E6, the 24th fret on a standard 24-fret guitar
    ) -> None:
        for name, value in (("min_freq", min_freq), ("max_freq", max_freq)):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{name} must be a finite positive number.")
        if min_freq <= 0 or max_freq <= min_freq:
            raise ValueError(
                "Frequency limits must be positive and max_freq must exceed min_freq."
            )

        self.min_freq = float(min_freq)
        self.max_freq = float(max_freq)
        self.set_sample_rate(sample_rate)

    def set_sample_rate(self, sample_rate: int) -> None:
        """Update sample rate and recalculate frequency-search boundaries."""
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, int)
            or sample_rate <= 0
        ):
            raise ValueError("Sample rate must be a positive integer.")
        if self.max_freq >= sample_rate / 2:
            raise ValueError(
                "max_freq must be below the sample rate's Nyquist frequency."
            )

        self.sample_rate = sample_rate
        # Search slightly beyond the nominal lag limits so peaks at exact
        # frequency boundaries retain neighboring samples for peak detection.
        # The refined frequency is checked against the configured limits below.
        self.min_period = max(2, math.floor(self.sample_rate / self.max_freq) - 10)
        self.max_period = math.ceil(self.sample_rate / self.min_freq) + 10

    def process_frame(self, signal: np.ndarray) -> LivePitch:
        """Processes a PCM audio buffer frame and computes pitch parameters."""
        rms = float(np.sqrt(np.mean(signal**2)))

        if rms < 0.0005:
            return LivePitch(is_silent=True, rms_level=rms)

        n = len(signal)

        if n < self.max_period + 10:
            return LivePitch(is_silent=True, rms_level=rms)

        r = np.correlate(signal, signal, mode="full")[n - 1 :]
        if r[0] == 0:
            return LivePitch(is_silent=True, rms_level=rms)

        # Adjust the result because longer delays have fewer overlapping samples.
        lags = np.arange(n)
        r_norm = r / (n - lags)
        r_norm /= r_norm[0]

        search_region = r_norm[self.min_period : self.max_period + 1]

        if len(search_region) < 3:
            return LivePitch(is_silent=True, rms_level=rms)

        # Find the strongest repeating patterns in the audio signal.
        local_peaks = (
            np.where(
                (search_region[1:-1] >= search_region[:-2])
                & (search_region[1:-1] > search_region[2:])
            )[0]
            + 1
        )

        # Ignore peaks that do not meet the confidence threshold.
        valid_peaks = local_peaks[search_region[local_peaks] >= 0.25]

        if len(valid_peaks) == 0:
            return LivePitch(is_silent=True, rms_level=rms)

        # Find the strongest repeating pattern.
        peak_values = search_region[valid_peaks]
        strongest_value = np.max(peak_values)

        # Treat very similar peaks as equally strong and choose the earliest one.
        # This helps favor the note's fundamental frequency.
        near_best_peaks = valid_peaks[peak_values >= strongest_value - 0.02]

        peak_idx = int(near_best_peaks[0] + self.min_period)
        peak_val = r_norm[peak_idx]

        # Refine the frequency estimate between nearby samples.
        peak_idx_rel = peak_idx - self.min_period

        if 0 < peak_idx_rel < len(search_region) - 1:
            y1 = search_region[peak_idx_rel - 1]
            y2 = search_region[peak_idx_rel]
            y3 = search_region[peak_idx_rel + 1]

            denominator = y1 - 2 * y2 + y3

            if denominator != 0:
                adjustment = 0.5 * (y1 - y3) / denominator
            else:
                adjustment = 0.0

            refined_lag = peak_idx + adjustment
        else:
            refined_lag = float(peak_idx)

        if refined_lag <= 0:
            return LivePitch(is_silent=True, rms_level=rms)

        freq = float(self.sample_rate) / refined_lag

        # Finite-frame autocorrelation can shift a boundary estimate by a
        # fraction of a period. Accept that small estimation error and clamp
        # it to the configured endpoint; larger out-of-range pitches remain
        # rejected (including their in-range subharmonics).
        boundary_tolerance = 0.01
        if freq < self.min_freq:
            if freq < self.min_freq * (1.0 - boundary_tolerance):
                return LivePitch(is_silent=True, rms_level=rms)
            freq = self.min_freq
        elif freq > self.max_freq:
            if freq > self.max_freq * (1.0 + boundary_tolerance):
                return LivePitch(is_silent=True, rms_level=rms)
            freq = self.max_freq

        note_name, pitch_class, cents = MusicTheory.frequency_to_note_info(freq)
        midi_number = MusicTheory.frequency_to_midi_number(freq)
        is_in_tune = abs(cents) <= IN_TUNE_TOLERANCE_CENTS

        return LivePitch(
            frequency=float(freq),
            note_name=note_name,
            pitch_class=pitch_class,
            midi_number=midi_number if midi_number is not None else -1,
            cents_deviation=float(cents),
            is_in_tune=is_in_tune,
            is_silent=False,
            rms_level=rms,
        )
