# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.
"""Benchmark Bragi's native chromagram against librosa chroma_stft.

This is an evaluation utility only. It does not change Bragi's runtime backend
or add librosa as an application dependency.

From the repository root:
    python -m pip install librosa
    python tools/benchmark_dsp_chroma_backends.py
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

from dsp.chromagram import ChromagramAnalyzer  # noqa: E402

SAMPLE_RATE = 48_000
FRAME_LENGTH = 4096
MAX_ACTIVE_PCS = 5
ROOT_MIDI_NUMBERS = (40, 43, 45, 48, 50, 52, 55, 57, 60, 64)
CHORD_QUALITIES = {
    "major": (0, 4, 7),
    "minor": (0, 3, 7),
    "diminished": (0, 3, 6),
    "augmented": (0, 4, 8),
    "power": (0, 7),
}


def build_test_frames() -> list[tuple[set[int], np.ndarray, str]]:
    """Build repeatable guitar-register notes and chords at three noise levels."""
    rng = np.random.default_rng(20270101)
    time_axis = np.arange(FRAME_LENGTH, dtype=np.float64) / SAMPLE_RATE
    frames: list[tuple[set[int], np.ndarray, str]] = []

    cases = [
        (f"{quality} root {root}", root, intervals, noise)
        for quality, intervals in CHORD_QUALITIES.items()
        for root in ROOT_MIDI_NUMBERS
        for noise in (0.0, 0.002, 0.01)
    ]

    for label, root, intervals, noise_level in cases:
        midi_notes = [root + interval for interval in intervals]
        expected_pcs = {midi % 12 for midi in midi_notes}
        signal = np.zeros(FRAME_LENGTH, dtype=np.float64)

        for midi_number in midi_notes:
            nominal_frequency = 440.0 * 2.0 ** ((midi_number - 69) / 12.0)
            detuning_cents = rng.uniform(-3.0, 3.0)
            frequency = nominal_frequency * 2.0 ** (detuning_cents / 1200.0)
            harmonic_count = min(10, int((SAMPLE_RATE * 0.48) / frequency))

            for harmonic in range(1, harmonic_count + 1):
                phase = rng.uniform(-np.pi, np.pi)
                amplitude = 1.0 / harmonic**1.2
                signal += amplitude * np.sin(
                    2.0 * np.pi * frequency * harmonic * time_axis + phase
                )

        peak = max(float(np.max(np.abs(signal))), 1e-12)
        signal /= peak
        if noise_level:
            signal += rng.normal(0.0, noise_level, FRAME_LENGTH)
        frames.append(
            (expected_pcs, signal.astype(np.float32), f"{label}, noise={noise_level:g}")
        )

    return frames


def select_active_pitch_classes(
    chroma: np.ndarray,
    threshold: float = 0.22,
) -> set[int]:
    """Apply a common normalized threshold and five-class output limit."""
    values = np.asarray(chroma, dtype=np.float64).reshape(12)
    maximum = float(np.max(values))
    if maximum <= 1e-12:
        return set()
    normalized = values / maximum
    candidates = [pc for pc, value in enumerate(normalized) if value >= threshold]
    candidates.sort(key=lambda pc: normalized[pc], reverse=True)
    return set(candidates[:MAX_ACTIVE_PCS])


def score_predictions(
    predictions: list[set[int]],
    targets: list[set[int]],
) -> tuple[float, float, float, float]:
    """Return micro precision, recall, F1, and exact-set accuracy."""
    true_positive = sum(
        len(prediction & target) for prediction, target in zip(predictions, targets)
    )
    false_positive = sum(
        len(prediction - target) for prediction, target in zip(predictions, targets)
    )
    false_negative = sum(
        len(target - prediction) for prediction, target in zip(predictions, targets)
    )
    precision = true_positive / max(true_positive + false_positive, 1)
    recall = true_positive / max(true_positive + false_negative, 1)
    f1 = 2.0 * precision * recall / max(precision + recall, 1e-12)
    exact = sum(
        prediction == target for prediction, target in zip(predictions, targets)
    ) / max(len(targets), 1)
    return precision, recall, f1, exact


def benchmark_backend(
    name: str,
    frames: list[tuple[set[int], np.ndarray, str]],
    analyzer,
    chroma_function,
    repeats: int,
) -> None:
    """Run a backend, score pitch-class detection, and report processing time."""
    targets = [expected for expected, _, _ in frames]
    predictions: list[set[int]] = []
    durations_ms: list[float] = []

    for _ in range(repeats):
        for expected, signal, _ in frames:
            start = time.perf_counter_ns()
            chroma = chroma_function(analyzer, signal)
            durations_ms.append((time.perf_counter_ns() - start) / 1_000_000)
            predictions.append(select_active_pitch_classes(chroma))

    repeated_targets = targets * repeats
    precision, recall, f1, exact = score_predictions(predictions, repeated_targets)
    print(f"\n{name}")
    print(f"  Pitch-class precision: {precision * 100:.2f}%")
    print(f"  Pitch-class recall:    {recall * 100:.2f}%")
    print(f"  Pitch-class F1:        {f1 * 100:.2f}%")
    print(f"  Exact pitch-class set: {exact * 100:.2f}%")
    print(f"  Median frame time:     {statistics.median(durations_ms):.3f} ms")
    print(f"  95th percentile time:  {np.percentile(durations_ms, 95):.3f} ms")


def native_chroma(analyzer: ChromagramAnalyzer, signal: np.ndarray) -> np.ndarray:
    analyzer.clear()
    _, chroma = analyzer.process_frame(signal)
    return chroma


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
    native = ChromagramAnalyzer(sample_rate=SAMPLE_RATE)

    def librosa_chroma(_analyzer: object, signal: np.ndarray) -> np.ndarray:
        chroma = librosa.feature.chroma_stft(
            y=signal,
            sr=SAMPLE_RATE,
            n_fft=FRAME_LENGTH,
            hop_length=FRAME_LENGTH,
            tuning=0.0,
            norm=np.inf,
            center=False,
        )
        return np.mean(chroma, axis=1)

    # Warm the implementations before measuring steady-state processing.
    for _, signal, _ in frames[:3]:
        native_chroma(native, signal)
        librosa_chroma(None, signal)

    print(f"librosa version: {librosa.__version__}")
    print(f"Python version:  {sys.version.split()[0]}")
    print(f"NumPy version:   {np.__version__}")
    print(f"Sample rate:     {SAMPLE_RATE} Hz")
    print(
        f"Frame length:    {FRAME_LENGTH} samples ({FRAME_LENGTH / SAMPLE_RATE * 1000:.2f} ms)"
    )
    print(f"Audio block:     2048 samples ({2048 / SAMPLE_RATE * 1000:.2f} ms)")
    print(f"Test frames:     {len(frames) * args.repeats}")
    print("Cases:           major, minor, diminished, augmented, and power chords")
    print("Noise levels:    clean, moderate, and elevated")

    benchmark_backend(
        "Bragi native FFT chromagram",
        frames,
        native,
        native_chroma,
        args.repeats,
    )
    benchmark_backend(
        "librosa chroma_stft",
        frames,
        None,
        librosa_chroma,
        args.repeats,
    )

    print(
        "\nInterpretation: compare pitch-class F1 and exact-set accuracy first, "
        "then processing time. A candidate must improve detection without "
        "introducing unacceptable latency or dependency cost."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
