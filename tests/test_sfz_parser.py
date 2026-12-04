from collections import Counter
from pathlib import Path

import pytest

from dsp.sample_library.sfz_parser import SfzParser


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PIANO_SFZ = (
    PROJECT_ROOT
    / "src"
    / "assets"
    / "audio"
    / "ear_training"
    / "piano"
    / "meta-piano.sfz"
)


def write_sfz(tmp_path, content, samples=()):
    """Create a temporary SFZ file and optional placeholder samples."""
    for sample in samples:
        (tmp_path / sample).write_bytes(b"sample")

    sfz_path = tmp_path / "test.sfz"
    sfz_path.write_text(content, encoding="utf-8")

    return sfz_path


class TestMetaPianoMapping:
    def test_parses_complete_meta_piano_mapping(self):
        mapping = SfzParser().parse(PIANO_SFZ)

        assert len(mapping.regions) == 352
        assert len({region.key for region in mapping.regions}) == 88

        key_counts = Counter(region.key for region in mapping.regions)

        assert all(count == 4 for count in key_counts.values())
        assert set(key_counts) == set(range(21, 109))

    def test_all_meta_piano_sample_references_exist(self):
        mapping = SfzParser().parse(PIANO_SFZ)

        assert all(
            region.sample_path.is_file()
            for region in mapping.regions
        )

    def test_global_settings_are_parsed(self):
        mapping = SfzParser().parse(PIANO_SFZ)

        assert mapping.global_settings == {
            "ampeg_release": "0.8",
            "amp_veltrack": "0",
            "pitch_random": "5",
            "amp_random": "1.5",
        }

    def test_velocity_layers_match_meta_piano(self):
        mapping = SfzParser().parse(PIANO_SFZ)

        layers = {
            (region.lovel, region.hivel)
            for region in mapping.regions
        }

        assert layers == {
            (1, 39),
            (24, 71),
            (56, 103),
            (88, 127),
        }

    def test_crossfade_settings_match_meta_piano(self):
        mapping = SfzParser().parse(PIANO_SFZ)

        regions_by_layer = {}

        for region in mapping.regions:
            layer = (region.lovel, region.hivel)
            regions_by_layer[layer] = region

        first = regions_by_layer[(1, 39)]
        second = regions_by_layer[(24, 71)]
        third = regions_by_layer[(56, 103)]
        fourth = regions_by_layer[(88, 127)]

        assert first.xfout_lovel == 24
        assert first.xfout_hivel == 39

        assert second.xfin_lovel == 24
        assert second.xfin_hivel == 39
        assert second.xfout_lovel == 56
        assert second.xfout_hivel == 71

        assert third.xfin_lovel == 56
        assert third.xfin_hivel == 71
        assert third.xfout_lovel == 88
        assert third.xfout_hivel == 103

        assert fourth.xfin_lovel == 88
        assert fourth.xfin_hivel == 103


class TestSfzParser:
    def test_resolves_global_group_and_region_inheritance(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<global>
ampeg_release=0.8
amp_veltrack=0
pitch_random=5

<group>
lovel=1 hivel=39
amp_random=1.5

<region>
key=60 sample=C4.wav

<group>
lovel=40 hivel=127

<region>
key=61 sample=C#4.wav
ampeg_release=1.2
""",
            samples=("C4.wav", "C#4.wav"),
        )

        mapping = SfzParser().parse(sfz_path)

        first, second = mapping.regions

        assert first.key == 60
        assert first.lovel == 1
        assert first.hivel == 39
        assert first.ampeg_release == 0.8
        assert first.amp_veltrack == 0.0
        assert first.amp_random == 1.5
        assert first.pitch_random == 5.0

        assert second.key == 61
        assert second.lovel == 40
        assert second.hivel == 127
        assert second.ampeg_release == 1.2

    def test_region_settings_override_group_settings(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<group>
lovel=1 hivel=127

<region>
key=60 sample=C4.wav lovel=20 hivel=80
""",
            samples=("C4.wav",),
        )

        mapping = SfzParser().parse(sfz_path, validate_samples=True)
        region = mapping.regions[0]

        assert region.lovel == 20
        assert region.hivel == 80

    def test_missing_sample_raises_file_not_found(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=missing.wav lovel=1 hivel=127
""",
        )

        with pytest.raises(FileNotFoundError, match="does not exist"):
            SfzParser().parse(sfz_path)

    def test_sample_path_cannot_escape_sfz_directory(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=../outside.wav lovel=1 hivel=127
""",
        )

        with pytest.raises(ValueError, match="escapes the SFZ directory"):
            SfzParser().parse(sfz_path, validate_samples=True)

    def test_missing_sfz_file_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="SFZ file not found"):
            SfzParser().parse(tmp_path / "missing.sfz")

    def test_empty_sfz_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(tmp_path, "")

        with pytest.raises(ValueError, match="no sample regions"):
            SfzParser().parse(sfz_path)

    def test_unsupported_section_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<master>
ampeg_release=0.8
""",
        )

        with pytest.raises(ValueError, match="Unsupported SFZ section"):
            SfzParser().parse(sfz_path)

    def test_unsupported_opcode_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=1 hivel=127 volume=0
""",
        )

        with pytest.raises(ValueError, match="Unsupported SFZ opcode 'volume'"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_invalid_opcode_syntax_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=1 hivel=127 invalid
""",
        )

        with pytest.raises(ValueError, match="Invalid SFZ syntax"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_duplicate_opcode_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 key=61 sample=C4.wav lovel=1 hivel=127
""",
        )

        with pytest.raises(ValueError, match="Duplicate opcode 'key'"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_missing_required_region_opcode_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=1
""",
        )

        with pytest.raises(ValueError, match="missing: hivel"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_opcode_outside_section_raises_value_error(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
ampeg_release=0.8
""",
        )

        with pytest.raises(ValueError, match="Opcode outside an SFZ section"):
            SfzParser().parse(sfz_path)

    def test_duplicate_region_mapping_is_rejected(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=1 hivel=127

<region>
key=60 sample=C4.wav lovel=1 hivel=127
""",
        )

        with pytest.raises(ValueError, match="Duplicate region mapping"):
            SfzParser().parse(sfz_path, validate_samples=False)


class TestSfzMappingValidation:
    @pytest.mark.parametrize("key", [20, 109])
    def test_rejects_keys_outside_piano_range(self, tmp_path, key):
        sfz_path = write_sfz(
            tmp_path,
            f"""
<region>
key={key} sample=C4.wav lovel=1 hivel=127
""",
        )

        with pytest.raises(ValueError, match="MIDI key outside piano range"):
            SfzParser().parse(sfz_path, validate_samples=False)

    @pytest.mark.parametrize(
        ("lovel", "hivel"),
        [
            (0, 127),
            (1, 128),
            (80, 20),
        ],
    )
    def test_rejects_invalid_velocity_ranges(
        self,
        tmp_path,
        lovel,
        hivel,
    ):
        sfz_path = write_sfz(
            tmp_path,
            f"""
<region>
key=60 sample=C4.wav lovel={lovel} hivel={hivel}
""",
        )

        with pytest.raises(ValueError):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_rejects_incomplete_crossfade_range(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=1 hivel=127 xfout_lovel=24
""",
        )

        with pytest.raises(ValueError, match="Incomplete crossfade range"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_rejects_invalid_crossfade_range(self, tmp_path):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=1 hivel=127
xfout_lovel=80 xfout_hivel=20
""",
        )

        with pytest.raises(ValueError, match="Invalid crossfade range"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_sample_path_cannot_escape_when_sample_validation_disabled(
        self, tmp_path
    ):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=../outside.wav lovel=1 hivel=127
""",
        )

        with pytest.raises(ValueError, match="escapes the SFZ directory"):
            SfzParser().parse(sfz_path, validate_samples=False)
    @pytest.mark.parametrize(
        ("opcode", "value"),
        [
            ("ampeg_release", "nan"),
            ("amp_veltrack", "inf"),
            ("amp_random", "-inf"),
            ("pitch_random", "nan"),
        ],
    )
    def test_rejects_non_finite_float_opcodes(
        self, tmp_path, opcode, value
    ):
        sfz_path = write_sfz(
            tmp_path,
            f"""
<region>
key=60 sample=C4.wav lovel=1 hivel=127 {opcode}={value}
""",
        )

        with pytest.raises(ValueError, match="Non-finite number"):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_rejects_crossfade_outside_region_velocity_range(
        self, tmp_path
    ):
        sfz_path = write_sfz(
            tmp_path,
            """
<region>
key=60 sample=C4.wav lovel=24 hivel=71
xfout_lovel=1 xfout_hivel=20
""",
        )

        with pytest.raises(
            ValueError, match="Crossfade range outside region velocity range"
        ):
            SfzParser().parse(sfz_path, validate_samples=False)

    @pytest.mark.parametrize(
        ("opcode", "value"),
        [
            ("ampeg_release", "-0.1"),
            ("amp_random", "-1"),
            ("pitch_random", "-1"),
        ],
    )
    def test_rejects_negative_float_opcodes(
        self, tmp_path, opcode, value
    ):
        sfz_path = write_sfz(
            tmp_path,
            f"""
<region>
key=60 sample=C4.wav lovel=1 hivel=127 {opcode}={value}
""",
        )

        with pytest.raises(
            ValueError, match=f"Invalid negative value for '{opcode}'"
        ):
            SfzParser().parse(sfz_path, validate_samples=False)

    def test_rejects_non_finite_inherited_opcode_when_overridden(
        self, tmp_path
    ):
        sfz_path = write_sfz(
            tmp_path,
            """
<global>
amp_random=nan

<region>
key=60 sample=C4.wav lovel=1 hivel=127 amp_random=1.5
""",
        )

        with pytest.raises(ValueError, match="Non-finite number"):
            SfzParser().parse(sfz_path, validate_samples=False)

    @pytest.mark.parametrize("section", ["global", "group"])
    @pytest.mark.parametrize(
        ("opcode", "invalid_value"),
        [
            ("key", 109),
            ("lovel", 0),
            ("hivel", 128),
            ("xfin_lovel", 0),
            ("xfin_hivel", 128),
            ("xfout_lovel", 0),
            ("xfout_hivel", 128),
        ],
    )
    def test_rejects_invalid_inherited_integer_when_overridden(
        self,
        tmp_path,
        section,
        opcode,
        invalid_value,
    ):
        sfz_path = write_sfz(
            tmp_path,
            f"""
    <{section}>
    {opcode}={invalid_value}

    <region>
    key=60 sample=C4.wav lovel=1 hivel=127
    """,
        )

        with pytest.raises(ValueError):
            SfzParser().parse(sfz_path, validate_samples=False)
