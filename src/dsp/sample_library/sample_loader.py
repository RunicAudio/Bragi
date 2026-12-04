"""
WAV sample loading for Bragi's sample-based instruments.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf


@dataclass(frozen=True, slots=True)
class LoadedSample:
    """Decoded audio sample and its native metadata."""

    audio: np.ndarray
    sample_rate: int

    @property
    def frames(self) -> int:
        return self.audio.shape[0]

    @property
    def channels(self) -> int:
        return self.audio.shape[1]


class SampleLoader:
    """Loads and validates stereo WAV samples."""

    @staticmethod
    def load(
        sample_path: str | Path,
        expected_sample_rate: int = 48000,
        expected_channels: int = 2,
    ) -> LoadedSample:
        path = Path(sample_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Sample file does not exist: {path}"
            )

        if (
            not isinstance(expected_sample_rate, int)
            or isinstance(expected_sample_rate, bool)
            or expected_sample_rate <= 0
        ):
            raise ValueError("Expected sample rate must be positive.")

        if (
            not isinstance(expected_channels, int)
            or isinstance(expected_channels, bool)
            or expected_channels <= 0
        ):
            raise ValueError("Expected channel count must be positive.")

        try:
            audio, sample_rate = sf.read(
                path,
                dtype="float32",
                always_2d=True,
            )
        except (RuntimeError, OSError) as exc:
            raise ValueError(
                f"Unable to decode sample: {path}"
            ) from exc

        info = sf.info(path)

        if info.format != "WAV":
            raise ValueError(
                f"Unexpected audio format in {path.name}: "
                f"expected WAV, got {info.format}."
            )

        if sample_rate != expected_sample_rate:
            raise ValueError(
                f"Unexpected sample rate in {path.name}: "
                f"expected {expected_sample_rate}, got {sample_rate}."
            )

        if audio.shape[1] != expected_channels:
            raise ValueError(
                f"Unexpected channel count in {path.name}: "
                f"expected {expected_channels}, got {audio.shape[1]}."
            )

        if audio.shape[0] == 0:
            raise ValueError(f"Sample contains no audio: {path.name}")

        if not np.isfinite(audio).all():
            raise ValueError(
                f"Sample contains non-finite audio data: {path.name}"
            )

        audio = np.ascontiguousarray(audio, dtype=np.float32)
        audio.setflags(write=False)

        return LoadedSample(
            audio=audio,
            sample_rate=sample_rate,
        )


