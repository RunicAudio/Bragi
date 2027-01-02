# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.
"""Benchmark Bragi's native pitch tracker against librosa's YIN estimator.

This is an evaluation utility only. It does not change Bragi's runtime backend
or add librosa as an application dependency.

From the repository root:
    python -m pip install librosa
    python tools/benchmark_dsp_pitch_backends.py
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from dsp.pitch_tracker import PitchTracker  # noqa: E402

SAMPLE_RATE = 48_000
FRAME_LENGTH = 4096
MIN_FREQUENCY = 27.0
MAX_FREQUENCY = 1318.51
AUDIO_BLOCK_SECONDS = 2048 / SAMPLE_RATE


def build_test_frames() -> list[tuple[float, np.ndarray]]:
    """Create repeatable harmonic-rich guitar-range frames with small detuning."""
    rng = np.random.default_rng(2027)
    time_axis = np.arange(FRAME_LENGTH, dtype=np.float64) / SAMPLE_RATE
    frames: list[tuple[float, np.ndarray]] = []

    for midi_number in range(40, 89, 4):
        nominal_frequency = 440.0 * 2.0 ** ((midi_number - 69) / 12.0)
        for cents in (-8.0, 0.0, 8.0):
            target_frequency = nominal_frequency * 2.0 ** (cents / 1200.0)
            signal = np.zeros(FRAME_LENGTH, dtype=np.float64)

            harmonic_count = min(8, int((SAMPLE_RATE * 0.48) / target_frequency))
            for harmonic in range(1, harmonic_count + 1):
                phase = rng.uniform(-np.pi, np.pi)
                amplitude = 1.0 / harmonic**1.2
                signal += amplitude * np.sin(
                    2.0 * np.pi * target_frequency * harmonic * time_axis + phase
                )

            signal /= max(float(np.max(np.abs(signal))), 1e-12)
            signal += rng.normal(0.0, 0.001, FRAME_LENGTH)
            frames.append((target_frequency, signal.astype(np.float32)))

    return frames


def cents_error(estimated_frequency: float, target_frequency: float) -> float:
    if estimated_frequency <= 0 or not np.isfinite(estimated_frequency):
        return float("inf")
    return float(1200.0 * np.log2(estimated_frequency / target_frequency))


def summarize(
    name: str,
    errors: list[float],
    durations_ms: list[float],
) -> None:
    valid_errors = [abs(error) for error in errors if np.isfinite(error)]
    invalid_count = len(errors) - len(valid_errors)

    if valid_errors:
        median_error = statistics.median(valid_errors)
        p95_error = float(np.percentile(valid_errors, 95))
        within_5_cents = sum(error <= 5.0 for error in valid_errors)
        within_10_cents = sum(error <= 10.0 for error in valid_errors)
    else:
        median_error = float("inf")
        p95_error = float("inf")
        within_5_cents = 0
        within_10_cents = 0

    print(f"\n{name}")
    print(f"  Median absolute error: {median_error:.2f} cents")
    print(f"  95th percentile error: {p95_error:.2f} cents")
    print(f"  Within ±5 cents:       {within_5_cents}/{len(errors) - invalid_count}")
    print(f"  Within ±10 cents:      {within_10_cents}/{len(errors) - invalid_count}")
    print(f"  Invalid estimates:     {invalid_count}/{len(errors)}")
    print(f"  Median frame time:     {statistics.median(durations_ms):.3f} ms")
    print(f"  95th percentile time:  {np.percentile(durations_ms, 95):.3f} ms")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repeats",
        type=int,
        default=5,
        help="Number of timed passes over the synthetic frame set (default: 5).",
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")

    try:
        import librosa
    except ImportError:
        print(
            "librosa is not installed. Install it in the active environment with:\n"
            "  python -m pip install librosa",
            file=sys.stderr,
        )
        return 2

    frames = build_test_frames()
    native = PitchTracker(
        sample_rate=SAMPLE_RATE,
        min_freq=MIN_FREQUENCY,
        max_freq=MAX_FREQUENCY,
    )

    # Warm both implementations before measuring steady-state performance.
    for _, signal in frames[:3]:
        native.process_frame(signal)
        librosa.yin(
            signal,
            fmin=MIN_FREQUENCY,
            fmax=MAX_FREQUENCY,
            sr=SAMPLE_RATE,
            frame_length=FRAME_LENGTH,
            hop_length=FRAME_LENGTH,
            center=False,
        )

    native_errors: list[float] = []
    native_times: list[float] = []
    librosa_errors: list[float] = []
    librosa_times: list[float] = []

    for _ in range(args.repeats):
        for target_frequency, signal in frames:
            start = time.perf_counter_ns()
            result = native.process_frame(signal)
            native_times.append((time.perf_counter_ns() - start) / 1_000_000)
            native_errors.append(
                cents_error(result.frequency, target_frequency)
                if not result.is_silent
                else float("inf")
            )

            start = time.perf_counter_ns()
            estimates = librosa.yin(
                signal,
                fmin=MIN_FREQUENCY,
                fmax=MAX_FREQUENCY,
                sr=SAMPLE_RATE,
                frame_length=FRAME_LENGTH,
                hop_length=FRAME_LENGTH,
                center=False,
            )
            librosa_times.append((time.perf_counter_ns() - start) / 1_000_000)
            estimate = float(np.median(estimates)) if estimates.size else 0.0
            librosa_errors.append(cents_error(estimate, target_frequency))

    print(f"librosa version: {librosa.__version__}")
    print(f"Python version:  {sys.version.split()[0]}")
    print(f"NumPy version:   {np.__version__}")
    print(f"Sample rate:     {SAMPLE_RATE} Hz")
    print(
        f"Frame length:    {FRAME_LENGTH} samples "
        f"({FRAME_LENGTH / SAMPLE_RATE * 1000:.2f} ms)"
    )
    print(f"Audio block:     2048 samples ({AUDIO_BLOCK_SECONDS * 1000:.2f} ms)")
    print(f"Test estimates:  {len(frames) * args.repeats}")

    summarize("Bragi native autocorrelation tracker", native_errors, native_times)
    summarize("librosa YIN", librosa_errors, librosa_times)

    print(
        "\nInterpretation: compare accuracy and steady-state frame time. "
        "A candidate must remain comfortably below the audio-block interval "
        "and must not reduce pitch accuracy before it is considered for an adapter."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
