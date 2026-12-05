import math
from pathlib import Path

import numpy as np
import pytest

from dsp.sample_library.sample_instrument import SampleInstrument
from dsp.sample_library.sample_loader import LoadedSample
from dsp.sample_library.sfz_parser import SfzMapping, SfzRegion


class FakeSampleCache:
    def __init__(self):
        self.loaded_paths = []

    def get(self, path):
        path = Path(path)
        self.loaded_paths.append(path)

        return LoadedSample(
            audio=np.zeros((100, 2), dtype=np.float32),
            sample_rate=48000,
        )


@pytest.fixture
def instrument():
    regions = (
        SfzRegion(
            key=60,
            sample_path=Path("layer1.wav"),
            lovel=1,
            hivel=39,
            ampeg_release=0.8,
            amp_veltrack=0,
            amp_random=1.5,
            pitch_random=5,
            xfout_lovel=24,
            xfout_hivel=39,
        ),
        SfzRegion(
            key=60,
            sample_path=Path("layer2.wav"),
            lovel=24,
            hivel=71,
            ampeg_release=0.8,
            amp_veltrack=0,
            amp_random=1.5,
            pitch_random=5,
            xfin_lovel=24,
            xfin_hivel=39,
            xfout_lovel=56,
            xfout_hivel=71,
        ),
        SfzRegion(
            key=60,
            sample_path=Path("layer3.wav"),
            lovel=56,
            hivel=103,
            ampeg_release=0.8,
            amp_veltrack=0,
            amp_random=1.5,
            pitch_random=5,
            xfin_lovel=56,
            xfin_hivel=71,
            xfout_lovel=88,
            xfout_hivel=103,
        ),
        SfzRegion(
            key=60,
            sample_path=Path("layer4.wav"),
            lovel=88,
            hivel=127,
            ampeg_release=0.8,
            amp_veltrack=0,
            amp_random=1.5,
            pitch_random=5,
            xfin_lovel=88,
            xfin_hivel=103,
        ),
    )

    mapping = SfzMapping(
        source_path=Path("test.sfz"),
        global_settings={},
        regions=regions,
    )

    cache = FakeSampleCache()

    return SampleInstrument(mapping, cache), cache


@pytest.mark.parametrize(
    ("velocity", "expected_layer"),
    [
        (1, "layer1.wav"),
        (23, "layer1.wav"),
        (40, "layer2.wav"),
        (55, "layer2.wav"),
        (72, "layer3.wav"),
        (87, "layer3.wav"),
        (104, "layer4.wav"),
        (127, "layer4.wav"),
    ],
)

def test_resolves_single_layer_outside_crossfades(
    instrument,
    velocity,
    expected_layer,
):
    player, _ = instrument

    selections = player.resolve(60, velocity)

    assert len(selections) == 1
    assert selections[0].region.sample_path == Path(expected_layer)
    assert selections[0].gain == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("velocity", "expected_layer"),
    [
        (24, "layer1.wav"),
        (39, "layer2.wav"),
        (56, "layer2.wav"),
        (71, "layer3.wav"),
        (88, "layer3.wav"),
        (103, "layer4.wav"),
    ],
)
def test_crossfade_boundaries(
    instrument,
    velocity,
    expected_layer,
):
    player, _ = instrument

    selections = player.resolve(60, velocity)

    assert len(selections) == 1
    assert selections[0].region.sample_path.name == expected_layer
    assert selections[0].gain == pytest.approx(1.0)

def test_equal_power_crossfade(instrument):
    player, _ = instrument

    selections = player.resolve(60, 32)

    gains = {
        selection.region.sample_path.name: selection.gain
        for selection in selections
    }

    position = 8 / 15

    assert gains["layer1.wav"] == pytest.approx(
        math.cos(position * math.pi / 2)
    )
    assert gains["layer2.wav"] == pytest.approx(
        math.sin(position * math.pi / 2)
    )

    assert (
        gains["layer1.wav"] ** 2
        + gains["layer2.wav"] ** 2
    ) == pytest.approx(1.0)


def test_crossfade_midpoint_has_equal_power_gains(instrument):
    player, _ = instrument

    selections = player.resolve(60, 32)

    gains = [selection.gain for selection in selections]

    assert len(gains) == 2
    assert sum(gain ** 2 for gain in gains) == pytest.approx(1.0)


def test_does_not_load_zero_gain_samples(instrument):
    player, cache = instrument

    player.resolve(60, 24)

    assert cache.loaded_paths == [Path("layer1.wav")]


def test_rejects_invalid_midi_key(instrument):
    player, _ = instrument

    with pytest.raises(ValueError):
        player.resolve(109, 96)


def test_rejects_invalid_velocity(instrument):
    player, _ = instrument

    with pytest.raises(ValueError):
        player.resolve(60, 128)


def test_rejects_boolean_midi_key(instrument):
    player, _ = instrument

    with pytest.raises(ValueError):
        player.resolve(True, 96)


def test_rejects_boolean_velocity(instrument):
    player, _ = instrument

    with pytest.raises(ValueError):
        player.resolve(60, True)


def test_rejects_unmapped_midi_key(instrument):
    player, _ = instrument

    with pytest.raises(ValueError, match="No sample mapping"):
        player.resolve(61, 96)

def test_preserves_falsy_injected_cache(instrument):
    player, _ = instrument

    class FalsyCache(FakeSampleCache):
        def __bool__(self):
            return False

    cache = FalsyCache()

    result = SampleInstrument(player.mapping, cache)

    assert result.cache is cache
