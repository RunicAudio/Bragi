"""
SFZ parser for Bragi's Meta Piano sample library.

Supports the SFZ subset used by meta-piano.sfz:
    <global>
    <group>
    <region>

Resolves inherited opcodes and validates sample references.
"""

from dataclasses import dataclass
from pathlib import Path
import math
import re


SUPPORTED_SECTIONS = {"global", "group", "region"}

SUPPORTED_OPCODES = {
    "ampeg_release",
    "amp_veltrack",
    "amp_random",
    "pitch_random",
    "lovel",
    "hivel",
    "xfin_lovel",
    "xfin_hivel",
    "xfout_lovel",
    "xfout_hivel",
    "key",
    "sample",
}

INTEGER_OPCODES = {
    "key",
    "lovel",
    "hivel",
    "xfin_lovel",
    "xfin_hivel",
    "xfout_lovel",
    "xfout_hivel",
}

FLOAT_OPCODES = {
    "ampeg_release",
    "amp_veltrack",
    "amp_random",
    "pitch_random",
}

SECTION_PATTERN = re.compile(r"<([a-zA-Z_]+)>")
OPCODE_PATTERN = re.compile(r"([a-zA-Z_][a-zA-Z0-9_]*)=([^\s]+)")


@dataclass(frozen=True)
class SfzRegion:
    """One resolved MIDI-key and velocity-layer sample mapping."""

    key: int
    sample_path: Path
    lovel: int
    hivel: int
    ampeg_release: float
    amp_veltrack: float
    amp_random: float
    pitch_random: float
    xfin_lovel: int | None = None
    xfin_hivel: int | None = None
    xfout_lovel: int | None = None
    xfout_hivel: int | None = None


@dataclass(frozen=True)
class SfzMapping:
    """Complete parsed SFZ mapping."""

    source_path: Path
    global_settings: dict
    regions: tuple[SfzRegion, ...]


class SfzParser:
    """Parses the SFZ subset used by the Meta Piano library."""

    def parse(
        self,
        sfz_path: str | Path,
        validate_samples: bool = True,
    ) -> SfzMapping:
        path = Path(sfz_path).resolve()

        if not path.is_file():
            raise FileNotFoundError(f"SFZ file not found: {path}")

        text = path.read_text(encoding="utf-8")

        global_settings = {}
        group_settings = {}
        regions = []

        current_section = None
        pending_region_lines = []

        def flush_region():
            if not pending_region_lines:
                return

            self._apply_opcodes(
                "\n".join(line_text for _, line_text in pending_region_lines),
                "region",
                global_settings,
                group_settings,
                regions,
                path.parent,
                pending_region_lines[0][0],
                validate_samples,
            )

            pending_region_lines.clear()

        for line_number, original_line in enumerate(
            text.splitlines(),
            start=1,
        ):
            line = original_line.split("//", 1)[0].strip()

            if not line:
                continue

            sections = list(SECTION_PATTERN.finditer(line))

            if not sections:
                if current_section is None:
                    raise ValueError(
                        f"Opcode outside an SFZ section at line {line_number}."
                    )

                if current_section == "region":
                    pending_region_lines.append((line_number, line))
                else:
                    self._apply_opcodes(
                        line,
                        current_section,
                        global_settings,
                        group_settings,
                        regions,
                        path.parent,
                        line_number,
                        validate_samples,
                    )

                continue

            prefix = line[:sections[0].start()].strip()

            if prefix:
                if current_section is None:
                    raise ValueError(
                        f"Opcode outside an SFZ section at line {line_number}."
                    )

                if current_section == "region":
                    pending_region_lines.append((line_number, prefix))
                else:
                    self._apply_opcodes(
                        prefix,
                        current_section,
                        global_settings,
                        group_settings,
                        regions,
                        path.parent,
                        line_number,
                        validate_samples,
                    )

            for index, section_match in enumerate(sections):
                section = section_match.group(1).lower()

                if section not in SUPPORTED_SECTIONS:
                    raise ValueError(
                        f"Unsupported SFZ section <{section}> "
                        f"at line {line_number}."
                    )

                if current_section == "region":
                    flush_region()

                current_section = section

                if section == "group":
                    group_settings = {}

                start = section_match.end()
                end = (
                    sections[index + 1].start()
                    if index + 1 < len(sections)
                    else len(line)
                )

                opcode_text = line[start:end].strip()

                if not opcode_text:
                    continue

                if section == "region":
                    pending_region_lines.append(
                        (line_number, opcode_text)
                    )
                else:
                    self._apply_opcodes(
                        opcode_text,
                        current_section,
                        global_settings,
                        group_settings,
                        regions,
                        path.parent,
                        line_number,
                        validate_samples,
                    )

        if current_section == "region":
            flush_region()

        if not regions:
            raise ValueError("SFZ file contains no sample regions.")

        mapping = SfzMapping(
            source_path=path,
            global_settings=dict(global_settings),
            regions=tuple(regions),
        )

        self.validate_mapping(mapping)

        return mapping

    @staticmethod
    def _validate_numeric_settings(settings, line_number):
        for opcode, value in settings.items():
            if opcode in INTEGER_OPCODES:
                try:
                    number = int(value)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid integer for '{opcode}' "
                        f"at line {line_number}: {value}"
                    ) from exc

                if opcode == "key" and not 21 <= number <= 108:
                    raise ValueError(
                        f"MIDI key outside piano range at line "
                        f"{line_number}: {number}"
                    )

                if opcode in {
                    "lovel",
                    "hivel",
                    "xfin_lovel",
                    "xfin_hivel",
                    "xfout_lovel",
                    "xfout_hivel",
                } and not 1 <= number <= 127:
                    raise ValueError(
                        f"Invalid velocity value for '{opcode}' "
                        f"at line {line_number}: {number}"
                    )

            elif opcode in FLOAT_OPCODES:
                try:
                    number = float(value)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid number for '{opcode}' "
                        f"at line {line_number}: {value}"
                    ) from exc

                if not math.isfinite(number):
                    raise ValueError(
                        f"Non-finite number for '{opcode}' "
                        f"at line {line_number}: {value}"
                    )

                if opcode in {
                    "ampeg_release",
                    "amp_random",
                    "pitch_random",
                } and number < 0:
                    raise ValueError(
                        f"Invalid negative value for '{opcode}' "
                        f"at line {line_number}: {value}"
                    )

    @staticmethod
    def _apply_opcodes(
        text,
        section,
        global_settings,
        group_settings,
        regions,
        sample_directory,
        line_number,
        validate_samples,
    ):
        matches = list(OPCODE_PATTERN.finditer(text))

        # Ensure no unparsed text remains between opcode declarations.
        remaining = OPCODE_PATTERN.sub("", text).strip()

        if remaining:
            raise ValueError(
                f"Invalid SFZ syntax at line {line_number}: {remaining}"
            )

        settings = {}

        for match in matches:
            opcode, value = match.groups()

            if opcode not in SUPPORTED_OPCODES:
                raise ValueError(
                    f"Unsupported SFZ opcode '{opcode}' "
                    f"at line {line_number}."
                )

            if opcode in settings:
                raise ValueError(
                    f"Duplicate opcode '{opcode}' at line {line_number}."
                )

            settings[opcode] = value

        if section == "global":
            SfzParser._validate_numeric_settings(settings, line_number)
            global_settings.update(settings)
            return

        if section == "group":
            SfzParser._validate_numeric_settings(settings, line_number)
            group_settings.update(settings)
            return

        if section != "region":
            raise ValueError(
                f"Invalid section '{section}' at line {line_number}."
            )

        resolved = {
            **global_settings,
            **group_settings,
            **settings,
        }

        required = {"key", "sample", "lovel", "hivel"}
        missing = required - resolved.keys()

        if missing:
            raise ValueError(
                f"Region at line {line_number} is missing: "
                f"{', '.join(sorted(missing))}."
            )

        converted = {}

        for opcode, value in resolved.items():
            if opcode in INTEGER_OPCODES:
                try:
                    converted[opcode] = int(value)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid integer for '{opcode}' "
                        f"at line {line_number}: {value}"
                    ) from exc

            elif opcode in FLOAT_OPCODES:
                try:
                    number = float(value)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid number for '{opcode}' "
                        f"at line {line_number}: {value}"
                    ) from exc

                if not math.isfinite(number):
                    raise ValueError(
                        f"Non-finite number for '{opcode}' "
                        f"at line {line_number}: {value}"
                    )

                if opcode in {
                    "ampeg_release",
                    "amp_random",
                    "pitch_random",
                } and number < 0:
                    raise ValueError(
                        f"Invalid negative value for '{opcode}' "
                        f"at line {line_number}: {value}"
                    )

                converted[opcode] = number

            elif opcode == "sample":
                converted[opcode] = value

        sample_path = (sample_directory / converted["sample"]).resolve()

        if not sample_path.is_relative_to(sample_directory.resolve()):
            raise ValueError(
                f"Sample path escapes the SFZ directory: "
                f"{converted['sample']}"
            )

        if validate_samples and not sample_path.is_file():
            raise FileNotFoundError(
                f"Sample referenced at line {line_number} "
                f"does not exist: {sample_path}"
            )

        region = SfzRegion(
            key=converted["key"],
            sample_path=sample_path,
            lovel=converted["lovel"],
            hivel=converted["hivel"],
            ampeg_release=converted.get("ampeg_release", 0.0),
            amp_veltrack=converted.get("amp_veltrack", 0.0),
            amp_random=converted.get("amp_random", 0.0),
            pitch_random=converted.get("pitch_random", 0.0),
            xfin_lovel=converted.get("xfin_lovel"),
            xfin_hivel=converted.get("xfin_hivel"),
            xfout_lovel=converted.get("xfout_lovel"),
            xfout_hivel=converted.get("xfout_hivel"),
        )

        regions.append(region)

    @staticmethod
    def validate_mapping(mapping: SfzMapping) -> None:
        """Validates MIDI keys and velocity ranges."""

        seen = set()

        for region in mapping.regions:
            if not 21 <= region.key <= 108:
                raise ValueError(
                    f"MIDI key outside piano range: {region.key}"
                )

            if not 1 <= region.lovel <= 127:
                raise ValueError(
                    f"Invalid lower velocity: {region.lovel}"
                )

            if not 1 <= region.hivel <= 127:
                raise ValueError(
                    f"Invalid upper velocity: {region.hivel}"
                )

            if region.lovel > region.hivel:
                raise ValueError(
                    f"Invalid velocity range for MIDI key {region.key}."
                )

            identity = (region.key, region.lovel, region.hivel)

            if identity in seen:
                raise ValueError(
                    f"Duplicate region mapping: {identity}"
                )

            seen.add(identity)

            for low, high in (
                (region.xfin_lovel, region.xfin_hivel),
                (region.xfout_lovel, region.xfout_hivel),
            ):

                if (low is None) != (high is None):
                    raise ValueError(
                        f"Incomplete crossfade range for MIDI key "
                        f"{region.key}."
                    )

                if low is not None and (
                    not 1 <= low <= 127
                    or not 1 <= high <= 127
                    or low > high
                ):
                    raise ValueError(
                        f"Invalid crossfade range for MIDI key "
                        f"{region.key}."
                    )
                if low is not None and (
                    low < region.lovel or high > region.hivel
                ):
                    raise ValueError(
                        "Crossfade range outside region velocity range "
                        f"for MIDI key {region.key}."
                    )
