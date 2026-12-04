"""
MIDI key and velocity resolution for SFZ-mapped instruments.
"""

from dataclasses import dataclass
import math

from dsp.sample_library.sample_cache import SampleCache
from dsp.sample_library.sample_loader import LoadedSample
from dsp.sample_library.sfz_parser import SfzMapping, SfzRegion


@dataclass(frozen=True, slots=True)
class SampleSelection:
    """A selected sample and its playback gain."""

    region: SfzRegion
    sample: LoadedSample
    gain: float


class SampleInstrument:
    """Resolves MIDI notes and velocities against an SFZ mapping."""

    def __init__(
        self,
        mapping: SfzMapping,
        cache: SampleCache | None = None,
    ):
        if not isinstance(mapping, SfzMapping):
            raise TypeError("Mapping must be an SfzMapping.")

        self.mapping = mapping
        self.cache = cache if cache is not None else SampleCache()

        self._regions_by_key: dict[int, tuple[SfzRegion, ...]] = {}

        grouped_regions = {}

        for region in mapping.regions:
            grouped_regions.setdefault(region.key, []).append(region)

        self._regions_by_key = {
            key: tuple(regions)
            for key, regions in grouped_regions.items()
        }

    @staticmethod
    def _validate_midi_key(midi_key: int) -> None:
        if (
            not isinstance(midi_key, int)
            or isinstance(midi_key, bool)
            or not 21 <= midi_key <= 108
        ):
            raise ValueError("MIDI key must be an integer from 21 to 108.")

    @staticmethod
    def _validate_velocity(velocity: int) -> None:
        if (
            not isinstance(velocity, int)
            or isinstance(velocity, bool)
            or not 1 <= velocity <= 127
        ):
            raise ValueError("Velocity must be an integer from 1 to 127.")

    @staticmethod
    def _crossfade_position(
        velocity: int,
        low: int,
        high: int,
    ) -> float:
        """Return normalized crossfade position from 0.0 to 1.0."""

        if low == high:
            return 1.0

        return (velocity - low) / (high - low)

    @classmethod
    def _region_gain(
        cls,
        region: SfzRegion,
        velocity: int,
    ) -> float:
        """Calculate the equal-power gain for one SFZ region."""

        gain = 1.0

        if (
            region.xfin_lovel is not None
            and region.xfin_lovel <= velocity <= region.xfin_hivel
        ):
            position = cls._crossfade_position(
                velocity,
                region.xfin_lovel,
                region.xfin_hivel,
            )

            gain *= math.sin(position * math.pi / 2)

        if (
            region.xfout_lovel is not None
            and region.xfout_lovel <= velocity <= region.xfout_hivel
        ):
            position = cls._crossfade_position(
                velocity,
                region.xfout_lovel,
                region.xfout_hivel,
            )

            gain *= math.cos(position * math.pi / 2)

        return gain

    def resolve(
        self,
        midi_key: int,
        velocity: int = 96,
    ) -> tuple[SampleSelection, ...]:
        """
        Resolve a MIDI key and velocity into one or two samples.

        Samples with zero gain are omitted, avoiding unnecessary loading
        at exact crossfade boundaries.
        """

        self._validate_midi_key(midi_key)
        self._validate_velocity(velocity)

        regions = self._regions_by_key.get(midi_key, ())

        active_regions = [
            region
            for region in regions
            if region.lovel <= velocity <= region.hivel
        ]

        if not active_regions:
            raise ValueError(
                f"No sample mapping for MIDI key {midi_key} "
                f"at velocity {velocity}."
            )

        selections = []

        for region in active_regions:
            gain = self._region_gain(region, velocity)

            if gain <= 1e-12:
                continue

            sample = self.cache.get(region.sample_path)

            selections.append(
                SampleSelection(
                    region=region,
                    sample=sample,
                    gain=gain,
                )
            )

        if not selections:
            raise ValueError(
                f"No playable sample mapping for MIDI key {midi_key} "
                f"at velocity {velocity}."
            )

        return tuple(selections)
