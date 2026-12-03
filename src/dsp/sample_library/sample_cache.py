"""
LRU cache for decoded instrument samples.
"""

from collections import OrderedDict
from pathlib import Path
import threading

from dsp.sample_library.sample_loader import (
    LoadedSample,
    SampleLoader,
)


DEFAULT_CACHE_SIZE_BYTES = 256 * 1024 * 1024


class SampleCache:
    """Thread-safe, memory-limited cache for decoded audio samples."""

    def __init__(
        self,
        max_size_bytes: int = DEFAULT_CACHE_SIZE_BYTES,
        loader=SampleLoader.load,
    ):
        if (
            not isinstance(max_size_bytes, int)
            or isinstance(max_size_bytes, bool)
            or max_size_bytes <= 0
        ):
            raise ValueError("Cache size must be a positive integer.")

        if not callable(loader):
            raise ValueError("Sample loader must be callable.")

        self.max_size_bytes = max_size_bytes
        self.loader = loader

        self._samples: OrderedDict[Path, LoadedSample] = OrderedDict()
        self._current_size_bytes = 0
        self._lock = threading.RLock()

    @property
    def current_size_bytes(self) -> int:
        """Return the total memory occupied by cached audio arrays."""

        with self._lock:
            return self._current_size_bytes

    @property
    def sample_count(self) -> int:
        """Return the number of cached samples."""

        with self._lock:
            return len(self._samples)

    def get(self, sample_path: str | Path) -> LoadedSample:
        """
        Return a cached sample or load it from disk.

        Recently accessed samples move to the most-recently-used position.
        """

        path = Path(sample_path).resolve()

        with self._lock:
            cached = self._samples.get(path)

            if cached is not None:
                self._samples.move_to_end(path)
                return cached

            sample = self.loader(path)
            sample_size = sample.audio.nbytes

            # Samples larger than the entire cache budget are returned
            # without evicting useful cached samples.
            if sample_size > self.max_size_bytes:
                return sample

            self._evict_until_fits(sample_size)

            self._samples[path] = sample
            self._current_size_bytes += sample_size

            return sample

    def _evict_until_fits(self, required_bytes: int) -> None:
        """Evict least-recently-used samples until space is available."""

        while (
            self._samples
            and self._current_size_bytes + required_bytes
            > self.max_size_bytes
        ):
            _, evicted_sample = self._samples.popitem(last=False)
            self._current_size_bytes -= evicted_sample.audio.nbytes

    def clear(self) -> None:
        """Remove all cached samples."""

        with self._lock:
            self._samples.clear()
            self._current_size_bytes = 0
            