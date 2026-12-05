from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import time

import numpy as np
import pytest

from dsp.sample_library.sample_cache import (
    DEFAULT_CACHE_SIZE_BYTES,
    SampleCache,
)
from dsp.sample_library.sample_loader import LoadedSample


def make_sample(frames: int = 100) -> LoadedSample:
    audio = np.zeros((frames, 2), dtype=np.float32)
    audio.setflags(write=False)
    return LoadedSample(audio=audio, sample_rate=48000)


def make_loader(sample=None):
    """Return a loader that records every requested path."""
    calls = []
    result = sample or make_sample()

    def loader(path):
        calls.append(Path(path))
        return result

    return loader, calls


class TestSampleCache:
    def test_uses_default_cache_size(self):
        cache = SampleCache()

        assert cache.max_size_bytes == DEFAULT_CACHE_SIZE_BYTES

    @pytest.mark.parametrize(
        "size",
        [0, -1, 1.5, True, "1024"],
    )
    def test_rejects_invalid_cache_size(self, size):
        with pytest.raises(ValueError, match="positive integer"):
            SampleCache(max_size_bytes=size)

    def test_rejects_non_callable_loader(self):
        with pytest.raises(ValueError, match="callable"):
            SampleCache(loader=None)

    def test_does_not_load_samples_during_initialization(self):
        loader, calls = make_loader()
        cache = SampleCache(loader=loader)

        assert calls == []
        assert cache.sample_count == 0
        assert cache.current_size_bytes == 0

    def test_loads_sample_on_first_request(self, tmp_path):
        loader, calls = make_loader()
        cache = SampleCache(loader=loader)

        path = tmp_path / "sample.wav"
        sample = cache.get(path)

        assert sample is not None
        assert calls == [path.resolve()]
        assert cache.sample_count == 1

    def test_returns_cached_sample_without_loading_again(self, tmp_path):
        loader, calls = make_loader()
        cache = SampleCache(loader=loader)

        path = tmp_path / "sample.wav"

        first = cache.get(path)
        second = cache.get(path)

        assert first is second
        assert len(calls) == 1

    def test_accounts_for_audio_memory(self, tmp_path):
        sample = make_sample(frames=100)
        cache = SampleCache(
            max_size_bytes=4096,
            loader=lambda path: sample,
        )

        cache.get(tmp_path / "sample.wav")

        assert cache.current_size_bytes == sample.audio.nbytes

    def test_normalizes_sample_paths(self, tmp_path):
        loader, calls = make_loader()
        cache = SampleCache(loader=loader)

        path = tmp_path / "sample.wav"
        alternative_path = tmp_path / "." / "sample.wav"

        first = cache.get(path)
        second = cache.get(alternative_path)

        assert first is second
        assert len(calls) == 1

    def test_evicts_least_recently_used_sample(self, tmp_path):
        sample_size = make_sample().audio.nbytes
        loader, calls = make_loader()

        cache = SampleCache(
            max_size_bytes=sample_size * 2,
            loader=loader,
        )

        path_a = tmp_path / "a.wav"
        path_b = tmp_path / "b.wav"
        path_c = tmp_path / "c.wav"

        cache.get(path_a)
        cache.get(path_b)

        # Make A more recently used than B.
        cache.get(path_a)

        # C requires eviction. B should be evicted.
        cache.get(path_c)

        assert cache.sample_count == 2
        assert cache.current_size_bytes == sample_size * 2

        # A remains cached.
        cache.get(path_a)
        assert len(calls) == 3

        # B was evicted and must be loaded again.
        cache.get(path_b)
        assert len(calls) == 4

    def test_evicts_multiple_samples_when_required(self, tmp_path):
        sample = make_sample()
        sample_size = sample.audio.nbytes
        loader, calls = make_loader(sample)

        cache = SampleCache(
            max_size_bytes=sample_size * 2,
            loader=loader,
        )

        cache.get(tmp_path / "a.wav")
        cache.get(tmp_path / "b.wav")
        cache.get(tmp_path / "c.wav")

        assert cache.sample_count == 2
        assert cache.current_size_bytes == sample_size * 2
        assert len(calls) == 3

    def test_does_not_cache_sample_larger_than_limit(self, tmp_path):
        sample = make_sample(frames=1000)
        loader, calls = make_loader(sample)

        cache = SampleCache(
            max_size_bytes=1024,
            loader=loader,
        )

        first = cache.get(tmp_path / "large.wav")
        second = cache.get(tmp_path / "large.wav")

        assert first is sample
        assert second is sample
        assert cache.sample_count == 0
        assert cache.current_size_bytes == 0
        assert len(calls) == 2

    def test_oversized_sample_does_not_evict_cached_samples(self, tmp_path):
        small_sample = make_sample(frames=10)
        large_sample = make_sample(frames=1000)

        def loader(path):
            if Path(path).name == "large.wav":
                return large_sample
            return small_sample

        cache = SampleCache(
            max_size_bytes=small_sample.audio.nbytes * 2,
            loader=loader,
        )

        small_path = tmp_path / "small.wav"
        large_path = tmp_path / "large.wav"

        cache.get(small_path)
        cache.get(large_path)

        assert cache.sample_count == 1
        assert cache.current_size_bytes == small_sample.audio.nbytes

        # The small sample remains cached.
        cache.get(small_path)
        assert cache.sample_count == 1

    def test_clear_removes_all_cached_samples(self, tmp_path):
        loader, calls = make_loader()
        cache = SampleCache(loader=loader)

        cache.get(tmp_path / "a.wav")
        cache.get(tmp_path / "b.wav")

        cache.clear()

        assert cache.sample_count == 0
        assert cache.current_size_bytes == 0

        # A cleared sample must be loaded again.
        cache.get(tmp_path / "a.wav")
        assert len(calls) == 3

    def test_loader_failure_does_not_cache_sample(self, tmp_path):
        calls = []

        def loader(path):
            calls.append(path)
            raise ValueError("Sample loading failed.")

        cache = SampleCache(loader=loader)
        path = tmp_path / "broken.wav"

        with pytest.raises(ValueError, match="Sample loading failed"):
            cache.get(path)

        assert cache.sample_count == 0
        assert cache.current_size_bytes == 0
        assert len(calls) == 1

    def test_concurrent_requests_load_sample_only_once(self, tmp_path):
        calls = []
        lock = threading.Lock()
        sample = make_sample()

        def loader(path):
            with lock:
                calls.append(path)

            time.sleep(0.05)
            return sample

        cache = SampleCache(loader=loader)
        path = tmp_path / "sample.wav"

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(
                executor.map(
                    lambda _: cache.get(path),
                    range(8),
                )
            )

        assert len(calls) == 1
        assert all(result is sample for result in results)
        assert cache.sample_count == 1
