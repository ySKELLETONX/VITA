"""Read-only, stdlib inspection of a local game directory; never runs the game."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import stat
import struct
import tempfile
from typing import Any
import xml.etree.ElementTree as ET


CHUNK_SIZE = 1024 * 1024
MAX_XML_BYTES = 2 * 1024 * 1024
MAX_PE_OFFSET = 16 * 1024 * 1024
MAX_PE_SECTIONS = 96
MAX_OPTIONAL_HEADER = 4096
MANIFEST_NAMES = {"microsoftgame.config", "appxmanifest.xml", "appxmanifest"}


class InspectionError(ValueError):
    """A fixed, non-sensitive error code suitable for the JSON report."""


def _inside(path: Path, directory: Path) -> bool:
    return path == directory or directory in path.parents


def _source_path(directory: Path, declared_name: str) -> Path:
    # PureWindowsPath also catches drive-relative paths and UNC paths on POSIX.
    windows_path = PureWindowsPath(declared_name)
    parts = declared_name.replace("\\", "/").split("/")
    if (not declared_name or "\x00" in declared_name or ":" in declared_name
            or windows_path.drive or windows_path.root
            or any(part == ".." for part in parts)):
        raise InspectionError("unsafe_source_path")
    candidate = directory.joinpath(*parts).resolve()
    if not _inside(candidate, directory) or candidate == directory:
        raise InspectionError("unsafe_source_path")
    return candidate


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def _local(name: str) -> str:
    return name.rsplit("}", 1)[-1]


class _NoDoctype(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise InspectionError("xml_doctype_forbidden")


def _manifest(directory: Path, name: str) -> dict[str, Any]:
    result: dict[str, Any] = {"name": name, "status": "unreadable"}
    try:
        path = _source_path(directory, name)
        if not path.is_file():
            raise InspectionError("source_not_regular_file")
        result["sha256"] = _sha256(path)
        with path.open("rb") as stream:
            data = stream.read(MAX_XML_BYTES + 1)
        if len(data) > MAX_XML_BYTES:
            raise InspectionError("xml_too_large")
        root = ET.fromstring(data, parser=ET.XMLParser(target=_NoDoctype()))
        executable_names: list[str] = []
        main_names: list[str] = []
        families: list[str] = []
        microsoft_config = name.casefold() == "microsoftgame.config"
        for element in root.iter():
            tag = _local(element.tag)
            attrs = {_local(key): value for key, value in element.attrib.items()}
            executable = None
            if microsoft_config and tag == "Executable":
                executable = attrs.get("Name")
                family = attrs.get("TargetDeviceFamily")
                if family:
                    families.append(family)
                if executable and attrs.get("IsMainExecutable", "").casefold() == "true":
                    main_names.append(executable)
            elif not microsoft_config and tag == "Application":
                executable = attrs.get("Executable")
            if executable:
                executable_names.append(executable)
            if tag == "TargetDeviceFamily" and attrs.get("Name"):
                families.append(attrs["Name"])
        result.update(status="parsed", executable_names=list(dict.fromkeys(executable_names)),
                      main_names=list(dict.fromkeys(main_names)),
                      target_device_families=list(dict.fromkeys(families)))
    except InspectionError as exc:
        result.update(status="rejected", error=str(exc))
    except ET.ParseError:
        result.update(status="invalid_xml", error="xml_parse_error")
    except (OSError, ValueError, RuntimeError):
        result.update(status="unreadable", error="source_read_error")
    return result


def _read_exact(stream: Any, size: int) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise InspectionError("truncated_pe")
    return data


def _pe_header(path: Path) -> dict[str, Any]:
    """Read only DOS/COFF/optional/section headers, with bounded offsets/counts."""
    with path.open("rb") as stream:
        file_size = path.stat().st_size
        dos = _read_exact(stream, 64)
        if dos[:2] != b"MZ":
            raise InspectionError("invalid_dos_signature")
        offset = struct.unpack_from("<I", dos, 60)[0]
        if offset < 64 or offset > MAX_PE_OFFSET:
            raise InspectionError("pe_offset_out_of_bounds")
        if offset + 24 > file_size:
            raise InspectionError("truncated_pe")
        stream.seek(offset)
        coff = _read_exact(stream, 24)
        if coff[:4] != b"PE\0\0":
            raise InspectionError("invalid_pe_signature")
        machine, count = struct.unpack_from("<HH", coff, 4)
        optional_size = struct.unpack_from("<H", coff, 20)[0]
        if not 1 <= count <= MAX_PE_SECTIONS:
            raise InspectionError("pe_section_count_out_of_bounds")
        if not 70 <= optional_size <= MAX_OPTIONAL_HEADER:
            raise InspectionError("pe_optional_header_out_of_bounds")
        table_offset = offset + 24 + optional_size
        if table_offset + count * 40 > file_size:
            raise InspectionError("truncated_pe")
        optional = _read_exact(stream, 70)
        magic = struct.unpack_from("<H", optional)[0]
        if magic not in (0x10B, 0x20B):
            raise InspectionError("unsupported_pe_optional_header")
        subsystem = struct.unpack_from("<H", optional, 68)[0]
        stream.seek(table_offset)
        table = _read_exact(stream, count * 40)
        sections = []
        for index in range(count):
            record = table[index * 40:(index + 1) * 40]
            raw_name = record[:8].split(b"\0", 1)[0]
            section_name = "".join(chr(byte) if 32 <= byte < 127 else "?" for byte in raw_name)
            virtual_size, virtual_address, raw_size, raw_offset = struct.unpack_from("<IIII", record, 8)
            sections.append({"name": section_name, "virtual_size": virtual_size,
                             "virtual_address": virtual_address, "raw_size": raw_size,
                             "raw_offset": raw_offset})
        return {"status": "parsed", "machine": machine,
                "machine_name": {0x14C: "I386", 0x8664: "AMD64", 0xAA64: "ARM64"}.get(machine, "unknown"),
                "format": "PE32+" if magic == 0x20B else "PE32",
                "number_of_sections": count, "sections": sections,
                "subsystem": subsystem,
                "subsystem_name": {1: "NATIVE", 2: "WINDOWS_GUI", 3: "WINDOWS_CUI",
                                   14: "XBOX", 16: "WINDOWS_BOOT_APPLICATION"}.get(subsystem, "unknown")}


def _main_executable(directory: Path, manifests: list[dict[str, Any]]) -> dict[str, Any]:
    # MicrosoftGame.Config is authoritative when present. Never guess among titles.
    configs = [item for item in manifests if item["name"].casefold() == "microsoftgame.config"]
    sources = configs or manifests
    if not sources:
        return {"status": "not_declared"}
    if any(item["status"] != "parsed" for item in sources):
        return {"status": "manifest_unavailable"}
    explicit = list(dict.fromkeys(name for item in sources for name in item["main_names"]))
    names = explicit or list(dict.fromkeys(name for item in sources for name in item["executable_names"]))
    if not names:
        return {"status": "not_declared"}
    if len(names) != 1:
        return {"status": "ambiguous", "candidate_count": len(names)}
    result: dict[str, Any] = {"declared_name": names[0], "status": "unreadable"}
    try:
        path = _source_path(directory, names[0])
        if not path.exists():
            result["status"] = "missing"
            return result
        if not path.is_file():
            raise InspectionError("source_not_regular_file")
        result.update(size=path.stat().st_size, sha256=_sha256(path), status="inspected")
        try:
            result["pe"] = _pe_header(path)
        except InspectionError as exc:
            result["pe"] = {"status": "invalid", "error": str(exc)}
    except InspectionError as exc:
        result.update(status="rejected", error=str(exc))
    except (OSError, ValueError, RuntimeError):
        result.update(status="unreadable", error="source_read_error")
    return result


def inspect_game(game_dir: Path | str) -> dict[str, Any]:
    directory = Path(game_dir).resolve(strict=True)
    if not directory.is_dir():
        raise InspectionError("game_dir_not_directory")
    inventory: list[dict[str, Any]] = []
    manifests: list[dict[str, Any]] = []
    rpf_headers: list[dict[str, Any]] = []
    for entry in sorted(directory.iterdir(), key=lambda item: (item.name.casefold(), item.name)):
        item: dict[str, Any] = {"name": entry.name}
        try:
            info = entry.lstat()
            kind = ("symlink" if stat.S_ISLNK(info.st_mode) else
                    "file" if stat.S_ISREG(info.st_mode) else
                    "directory" if stat.S_ISDIR(info.st_mode) else "other")
            item.update(kind=kind, size=info.st_size if kind == "file" else None)
            # Directory reparse points and other special files are never traversed.
            if kind in ("file", "symlink"):
                if entry.name.casefold() in MANIFEST_NAMES:
                    manifests.append(_manifest(directory, entry.name))
                elif entry.suffix.casefold() == ".rpf":
                    header: dict[str, Any] = {"name": entry.name}
                    try:
                        source = _source_path(directory, entry.name)
                        if not source.is_file():
                            raise InspectionError("source_not_regular_file")
                        with source.open("rb") as stream:
                            data = stream.read(16)
                        header.update(status="read", byte_count=len(data), first_16_bytes_hex=data.hex())
                    except InspectionError as exc:
                        header.update(status="rejected", error=str(exc))
                    except (OSError, ValueError, RuntimeError):
                        header.update(status="unreadable", error="source_read_error")
                    rpf_headers.append(header)
        except OSError:
            item.update(kind="unknown", size=None, error="metadata_read_error")
        inventory.append(item)
    evidence = [{"manifest": item["name"], "declared_family": family}
                for item in manifests if item["status"] == "parsed"
                for family in item["target_device_families"]
                if family.casefold() in {"scarlett", "xbox.scarlett", "microsoft.xbox.scarlett"}]
    return {"schema_version": 1, "authenticity": "unverified", "runtime": "not_tested",
            "target_family": "Scarlett" if evidence else "unknown",
            "native_pc_supported": False if evidence else None,
            "classification": {"basis": "manifest_inference" if evidence else "insufficient_evidence",
                               "evidence": evidence},
            "inventory_scope": "root_only", "root_inventory": inventory,
            "manifests": manifests, "main_executable": _main_executable(directory, manifests),
            "rpf_headers": rpf_headers}


def _output_path(output: Path | str, directory: Path) -> Path:
    destination = Path(output).resolve()
    if _inside(destination, directory):
        raise InspectionError("output_inside_game_dir")
    return destination


def _write_report(destination: Path, directory: Path, report: dict[str, Any]) -> None:
    # Replace the output directory entry, never truncate an existing hard link
    # that could refer to a game file despite having a path outside game_dir.
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         prefix=".vita-inspect-", suffix=".tmp",
                                         dir=destination.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(report, stream, ensure_ascii=True, indent=2)
            stream.write("\n")
        destination = _output_path(destination, directory)
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", required=True, type=Path, help="Local game directory (read only)")
    parser.add_argument("--output", required=True, type=Path, help="JSON file outside the game directory")
    args = parser.parse_args(argv)
    try:
        directory = args.game_dir.resolve(strict=True)
        if not directory.is_dir():
            raise InspectionError("game_dir_not_directory")
        destination = _output_path(args.output, directory)
        report = inspect_game(directory)
        # Recheck after inspection, including an existing output symlink's target.
        destination = _output_path(destination, directory)
        _write_report(destination, directory, report)
    except InspectionError as exc:
        parser.error(str(exc))
    except (OSError, ValueError, RuntimeError):
        parser.error("inspection_or_output_io_error")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
