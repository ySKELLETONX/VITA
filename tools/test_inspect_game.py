"""Synthetic fixtures only: python -B -m unittest discover -s tools -v."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

import inspect_game


def minimal_pe(*, magic=0x20B, sections=1, pe_offset=128):
    optional_size = 240 if magic == 0x20B else 224
    data = bytearray(pe_offset + 24 + optional_size + sections * 40)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, pe_offset)
    data[pe_offset:pe_offset + 4] = b"PE\0\0"
    struct.pack_into("<HH", data, pe_offset + 4, 0x8664, sections)
    struct.pack_into("<H", data, pe_offset + 20, optional_size)
    struct.pack_into("<H", data, pe_offset + 24, magic)
    struct.pack_into("<H", data, pe_offset + 24 + 68, 2)
    for index in range(sections):
        start = pe_offset + 24 + optional_size + index * 40
        data[start:start + 8] = b".text\0\0\0"
        struct.pack_into("<IIII", data, start + 8, 0x10, 0x1000, 0, 0)
    return bytes(data)


class InspectGameTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.game = self.base / "game"
        self.game.mkdir()

    def config(self, name="GTA.exe", family="Scarlett", extra=""):
        xml = ('<Game xmlns="urn:microsoft:game"><ExecutableList>'
               f'<Executable Name="{name}" TargetDeviceFamily="{family}"/>'
               f'{extra}</ExecutableList></Game>')
        path = self.game / "MicrosoftGame.Config"
        path.write_text(xml, encoding="utf-8")
        return path

    def inspect(self):
        return inspect_game.inspect_game(self.game)

    def test_namespaced_config_pe_hash_inventory_and_rpf(self):
        config = self.config()
        executable = minimal_pe()
        (self.game / "GTA.exe").write_bytes(executable)
        (self.game / "unrelated.exe").write_bytes(b"not the main executable")
        (self.game / "update.RPF").write_bytes(bytes(range(64)))
        nested = self.game / "nested"
        nested.mkdir()
        (nested / "hidden.rpf").write_bytes(b"not inventoried")
        actual_sha = inspect_game._sha256
        with mock.patch.object(inspect_game, "_sha256", wraps=actual_sha) as hasher:
            report = self.inspect()
        self.assertEqual({call.args[0].name for call in hasher.call_args_list},
                         {"GTA.exe", "MicrosoftGame.Config"})
        self.assertEqual(report["target_family"], "Scarlett")
        self.assertIs(report["native_pc_supported"], False)
        self.assertEqual(report["classification"]["basis"], "manifest_inference")
        self.assertEqual(report["authenticity"], "unverified")
        self.assertEqual(report["runtime"], "not_tested")
        main = report["main_executable"]
        self.assertEqual(main["sha256"], hashlib.sha256(executable).hexdigest())
        self.assertEqual(report["manifests"][0]["sha256"], hashlib.sha256(config.read_bytes()).hexdigest())
        self.assertEqual(main["pe"]["machine"], 0x8664)
        self.assertEqual(main["pe"]["subsystem"], 2)
        self.assertEqual(main["pe"]["number_of_sections"], 1)
        self.assertEqual(main["pe"]["sections"][0]["name"], ".text")
        self.assertEqual(report["rpf_headers"], [{"name": "update.RPF", "status": "read",
                         "byte_count": 16, "first_16_bytes_hex": bytes(range(16)).hex()}])
        inventory = {item["name"]: item for item in report["root_inventory"]}
        self.assertEqual(inventory["GTA.exe"]["size"], len(executable))
        self.assertEqual(inventory["nested"]["kind"], "directory")
        self.assertNotIn("hidden.rpf", inventory)

    def test_namespaced_appx_fallback(self):
        (self.game / "AppxManifest.xml").write_text(
            '<p:Package xmlns:p="urn:appx"><p:Dependencies>'
            '<p:TargetDeviceFamily Name="Xbox.Scarlett"/></p:Dependencies>'
            '<p:Applications><p:Application Executable="GTA.exe"/>'
            '</p:Applications></p:Package>', encoding="utf-8")
        (self.game / "GTA.exe").write_bytes(minimal_pe(magic=0x10B))
        report = self.inspect()
        self.assertEqual(report["target_family"], "Scarlett")
        self.assertEqual(report["main_executable"]["pe"]["format"], "PE32")

    def test_unknown_family_does_not_assert_pc_support(self):
        self.config(family="PC")
        report = self.inspect()
        self.assertEqual(report["target_family"], "unknown")
        self.assertIsNone(report["native_pc_supported"])

    def test_missing_executable(self):
        self.config()
        result = self.inspect()["main_executable"]
        self.assertEqual(result["status"], "missing")
        self.assertNotIn("sha256", result)

    def test_no_manifest_never_guesses_executable(self):
        (self.game / "GTA.exe").write_bytes(minimal_pe())
        self.assertEqual(self.inspect()["main_executable"]["status"], "not_declared")

    def test_traversal_absolute_drive_unc_and_stream_paths_rejected(self):
        (self.base / "outside.exe").write_bytes(minimal_pe())
        for name in ("../outside.exe", "..\\outside.exe", "sub/../../outside.exe",
                     "C:\\outside.exe", "C:outside.exe", "/outside.exe",
                     "\\\\server\\share\\outside.exe", "GTA.exe:secret", "."):
            with self.subTest(name=name):
                self.config(name=name)
                result = self.inspect()["main_executable"]
                self.assertEqual(result["status"], "rejected")
                self.assertEqual(result["error"], "unsafe_source_path")
                self.assertNotIn("sha256", result)

    def test_nested_executable_with_windows_separator(self):
        (self.game / "bin").mkdir()
        (self.game / "bin" / "GTA.exe").write_bytes(minimal_pe())
        self.config(name="bin\\GTA.exe")
        self.assertEqual(self.inspect()["main_executable"]["status"], "inspected")

    def test_ambiguous_declarations_do_not_hash_executables(self):
        self.config(extra='<Executable Name="launcher.exe"/>')
        with mock.patch.object(inspect_game, "_pe_header") as pe:
            self.assertEqual(self.inspect()["main_executable"]["status"], "ambiguous")
            pe.assert_not_called()

    def test_explicit_main_declaration(self):
        self.config(name="launcher.exe", extra='<Executable Name="GTA.exe" IsMainExecutable="true"/>')
        (self.game / "GTA.exe").write_bytes(minimal_pe())
        self.assertEqual(self.inspect()["main_executable"]["declared_name"], "GTA.exe")

    def test_config_precedes_appx(self):
        self.config()
        (self.game / "AppxManifest.xml").write_text(
            '<Package><Application Executable="other.exe"/></Package>', encoding="utf-8")
        self.assertEqual(self.inspect()["main_executable"]["declared_name"], "GTA.exe")

    def test_invalid_xml_and_doctype_rejected(self):
        payloads = [(b"<Game>", "invalid_xml"),
                    (b'<!DOCTYPE Game [<!ENTITY x "GTA.exe">]><Game>&x;</Game>', "rejected"),
                    ('<?xml version="1.0" encoding="utf-16"?>'
                     '<!DOCTYPE Game [<!ENTITY x "GTA.exe">]><Game>&x;</Game>'.encode("utf-16"), "rejected")]
        for data, status in payloads:
            with self.subTest(status=status, encoding=data[:4]):
                (self.game / "MicrosoftGame.Config").write_bytes(data)
                report = self.inspect()
                self.assertEqual(report["manifests"][0]["status"], status)
                self.assertEqual(report["main_executable"]["status"], "manifest_unavailable")

    def test_oversized_xml_is_hashed_but_not_parsed(self):
        self.config()
        with mock.patch.object(inspect_game, "MAX_XML_BYTES", 8):
            result = self.inspect()["manifests"][0]
        self.assertEqual(result["error"], "xml_too_large")
        self.assertIn("sha256", result)

    def test_short_rpf_header(self):
        (self.game / "short.rpf").write_bytes(b"RPF")
        self.assertEqual(self.inspect()["rpf_headers"][0]["byte_count"], 3)

    def test_unrelated_manifest_values_are_not_disclosed(self):
        (self.game / "MicrosoftGame.Config").write_text(
            '<Game><Identity Publisher="private publisher"/>'
            '<Secret>private token</Secret><ExecutableList>'
            '<Executable Name="GTA.exe" TargetDeviceFamily="Scarlett" '
            'LaunchArguments="private argument"/></ExecutableList></Game>', encoding="utf-8")
        output = json.dumps(self.inspect())
        for value in ("private publisher", "private token", "private argument"):
            self.assertNotIn(value, output)

    def test_malformed_pe_headers_are_bounded(self):
        valid = minimal_pe()
        invalid_offset = bytearray(valid)
        struct.pack_into("<I", invalid_offset, 60, inspect_game.MAX_PE_OFFSET + 1)
        invalid_sections = bytearray(valid)
        struct.pack_into("<H", invalid_sections, 128 + 6, 65535)
        invalid_optional = bytearray(valid)
        struct.pack_into("<H", invalid_optional, 128 + 20, 65535)
        invalid_magic = bytearray(valid)
        struct.pack_into("<H", invalid_magic, 128 + 24, 0)
        invalid_signature = bytearray(valid)
        invalid_signature[128:132] = b"NOPE"
        cases = [(b"", "truncated_pe"), (b"x" * 64, "invalid_dos_signature"),
                 (valid[:-1], "truncated_pe"), (invalid_offset, "pe_offset_out_of_bounds"),
                 (invalid_sections, "pe_section_count_out_of_bounds"),
                 (invalid_optional, "pe_optional_header_out_of_bounds"),
                 (invalid_magic, "unsupported_pe_optional_header"),
                 (invalid_signature, "invalid_pe_signature")]
        self.config()
        for data, code in cases:
            with self.subTest(code=code):
                (self.game / "GTA.exe").write_bytes(data)
                main = self.inspect()["main_executable"]
                self.assertEqual(main["pe"], {"status": "invalid", "error": code})
                self.assertEqual(main["sha256"], hashlib.sha256(data).hexdigest())

    def symlink(self, link, target, directory=False):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Symlinks unavailable: {type(exc).__name__}")

    def test_executable_symlink_escape_rejected(self):
        outside = self.base / "outside.exe"
        outside.write_bytes(minimal_pe())
        self.symlink(self.game / "GTA.exe", outside)
        self.config()
        self.assertEqual(self.inspect()["main_executable"]["error"], "unsafe_source_path")

    def test_manifest_symlink_escape_rejected(self):
        outside = self.base / "outside.xml"
        outside.write_text("<Game/>", encoding="utf-8")
        self.symlink(self.game / "MicrosoftGame.Config", outside)
        result = self.inspect()["manifests"][0]
        self.assertEqual(result["error"], "unsafe_source_path")
        self.assertNotIn("sha256", result)

    def test_rpf_symlink_escape_rejected(self):
        outside = self.base / "outside.rpf"
        outside.write_bytes(b"private bytes")
        self.symlink(self.game / "data.rpf", outside)
        result = self.inspect()["rpf_headers"][0]
        self.assertEqual(result["error"], "unsafe_source_path")
        self.assertNotIn("first_16_bytes_hex", result)

    def test_output_inside_game_is_rejected_before_inspection(self):
        for output in (self.game / "report.json", self.game, self.game / "new" / "report.json"):
            with self.subTest(output=output), contextlib.redirect_stderr(io.StringIO()):
                with mock.patch.object(inspect_game, "inspect_game") as inspect:
                    with self.assertRaises(SystemExit) as raised:
                        inspect_game.main(["--game-dir", str(self.game), "--output", str(output)])
                    self.assertEqual(raised.exception.code, 2)
                    inspect.assert_not_called()
        self.assertEqual(list(self.game.iterdir()), [])

    def test_output_symlink_into_game_is_rejected(self):
        target = self.game / "keep.json"
        target.write_text("keep", encoding="utf-8")
        output = self.base / "report.json"
        self.symlink(output, target)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            inspect_game.main(["--game-dir", str(self.game), "--output", str(output)])
        self.assertEqual(target.read_text(encoding="utf-8"), "keep")

    def test_output_parent_symlink_into_game_is_rejected(self):
        alias = self.base / "alias"
        self.symlink(alias, self.game, directory=True)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            inspect_game.main(["--game-dir", str(self.game), "--output", str(alias / "report.json")])
        self.assertFalse((self.game / "report.json").exists())

    def test_cli_writes_json_outside_and_preserves_game_bytes(self):
        self.config()
        (self.game / "GTA.exe").write_bytes(minimal_pe())
        before = {path.name: path.read_bytes() for path in self.game.iterdir()}
        output = self.base / "report.json"
        self.assertEqual(inspect_game.main(["--game-dir", str(self.game), "--output", str(output)]), 0)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(report["main_executable"]["status"], "inspected")
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.game.iterdir()})
        self.assertNotIn(str(self.game), output.read_text(encoding="utf-8"))

    def test_external_output_hardlink_cannot_modify_game_file(self):
        self.config()
        executable = self.game / "GTA.exe"
        original = minimal_pe()
        executable.write_bytes(original)
        output = self.base / "report.json"
        try:
            output.hardlink_to(executable)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Hard links unavailable: {type(exc).__name__}")
        self.assertEqual(inspect_game.main(["--game-dir", str(self.game), "--output", str(output)]), 0)
        self.assertEqual(executable.read_bytes(), original)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["runtime"], "not_tested")
        self.assertEqual(list(self.base.glob(".vita-inspect-*.tmp")), [])

    def test_existing_output_can_be_replaced(self):
        output = self.base / "report.json"
        output.write_text("old report", encoding="utf-8")
        inspect_game.main(["--game-dir", str(self.game), "--output", str(output)])
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["authenticity"], "unverified")
        self.assertEqual(list(self.base.glob(".vita-inspect-*.tmp")), [])

    def test_missing_directory_and_missing_output_parent(self):
        for directory, output in ((self.base / "missing", self.base / "report.json"),
                                  (self.game, self.base / "missing" / "report.json")):
            with self.subTest(directory=directory), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    inspect_game.main(["--game-dir", str(directory), "--output", str(output)])
                self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
