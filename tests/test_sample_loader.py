from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from dsp.sample_library.sample_loader import (
    LoadedSample,
    SampleLoader,
)


@pytest.fixture
def sample_file(tmp_path):
    """Create a valid stereo 48 kHz WAV sample."""
    path = tmp_path / "test_sample.wav"

    audio = np.zeros((4800, 2), dtype=np.float32)
    audio[:, 0] = 0.25
    audio[:, 1] = -0.25

    sf.write(
        path,
        audio,
        samplerate=48000,
        subtype="PCM_24",
    )

    return path


class TestSampleLoading:

    def test_loads_stereo_wav(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert isinstance(sample, LoadedSample)
        assert isinstance(sample.audio, np.ndarray)
        assert sample.audio.shape == (4800, 2)
        assert sample.audio.dtype == np.float32

    def test_preserves_native_sample_rate(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert sample.sample_rate == 48000

    def test_reports_frame_count(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert sample.frames == 4800

    def test_reports_channel_count(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert sample.channels == 2

    def test_returns_contiguous_audio(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert sample.audio.flags.c_contiguous

    def test_returns_finite_audio(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert np.isfinite(sample.audio).all()

    def test_returns_read_only_audio(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert not sample.audio.flags.writeable

        with pytest.raises(ValueError):
            sample.audio[0, 0] = 1.0

    def test_preserves_stereo_channels(self, sample_file):
        sample = SampleLoader.load(sample_file)

        assert np.all(sample.audio[:, 0] > 0)
        assert np.all(sample.audio[:, 1] < 0)

    def test_rejects_missing_file(self, tmp_path):
        path = tmp_path / "missing.wav"

        with pytest.raises(FileNotFoundError):
            SampleLoader.load(path)

    @pytest.mark.parametrize(
        "sample_rate",
        [0, -1, 44100.5, True, "48000"],
    )
    def test_rejects_invalid_expected_sample_rate(
        self,
        sample_file,
        sample_rate,
    ):
        with pytest.raises(ValueError):
            SampleLoader.load(
                sample_file,
                expected_sample_rate=sample_rate,
            )

    @pytest.mark.parametrize(
        "channels",
        [0, -1, 2.5, True, "2"],
    )
    def test_rejects_invalid_expected_channel_count(
        self,
        sample_file,
        channels,
    ):
        with pytest.raises(ValueError):
            SampleLoader.load(
                sample_file,
                expected_channels=channels,
            )

    def test_rejects_unexpected_sample_rate(
        self,
        sample_file,
    ):
        with pytest.raises(ValueError, match="Unexpected sample rate"):
            SampleLoader.load(
                sample_file,
                expected_sample_rate=44100,
            )

    def test_rejects_unexpected_channel_count(
        self,
        sample_file,
    ):
        with pytest.raises(ValueError, match="Unexpected channel count"):
            SampleLoader.load(
                sample_file,
                expected_channels=1,
            )

    def test_rejects_empty_audio(self, tmp_path):
        path = tmp_path / "empty.wav"

        sf.write(
            path,
            np.empty((0, 2), dtype=np.float32),
            samplerate=48000,
        )

        with pytest.raises(ValueError, match="no audio"):
            SampleLoader.load(path)

    def test_rejects_invalid_audio_file(self, tmp_path):
        path = tmp_path / "invalid.wav"
        path.write_text("This is not a WAV file.")

        with pytest.raises(ValueError, match="Unable to decode"):
            SampleLoader.load(path)

    def test_rejects_non_wav_audio_format(self, tmp_path):
        path = tmp_path / "test_sample.flac"

        audio = np.zeros((4800, 2), dtype=np.float32)

        sf.write(
            path,
            audio,
            samplerate=48000,
            format="FLAC",
        )

        with pytest.raises(ValueError, match="Unexpected audio format"):
            SampleLoader.load(path)
