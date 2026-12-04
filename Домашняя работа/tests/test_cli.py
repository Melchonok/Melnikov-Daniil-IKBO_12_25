"""Check XML output and process behavior through the normal entry point."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as xml


PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "src" / "main.py"


def launch(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the actual command-line program and capture its output."""
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *args],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


class CliTests(unittest.TestCase):
    """Cover both file parameters and the observable exit status."""

    def setUp(self) -> None:
        """Create isolated input and output paths with spaces."""
        space = tempfile.TemporaryDirectory(prefix="config14 cli ")
        self.addCleanup(space.cleanup)
        self.input = Path(space.name) / "source file.cfg"
        self.output = Path(space.name) / "translated file.xml"

    def convert(self) -> subprocess.CompletedProcess[str]:
        """Run the file-to-file translation with both named flags."""
        return launch(
            "--input", str(self.input), "--output", str(self.output)
        )

    def test_writes_well_formed_nested_xml(self) -> None:
        """Check child order, XML encoding, and nested computed values."""
        self.input.write_text(
            "set zero = 0;\n{empty => {}, group => {item => ?(+ zero 3)}}",
            encoding="utf-8-sig",
        )
        result = self.convert()
        self.assertEqual(result.returncode, 0, result.stderr)
        root = xml.parse(self.output).getroot()
        self.assertEqual(root.tag, "config")
        self.assertEqual([child.tag for child in root], ["empty", "group"])
        self.assertEqual(root.findtext("group/item"), "3")
        self.assertIn(b"encoding='utf-8'", self.output.read_bytes())

    def test_numeric_root_and_short_flags(self) -> None:
        """Write a scalar root value using the short form of both options."""
        self.input.write_text("-3.5", encoding="utf-8")
        result = launch("-i", str(self.input), "-o", str(self.output))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(xml.parse(self.output).getroot().text, "-3.5")

    def test_syntax_error_keeps_existing_output(self) -> None:
        """Locate the failing line and leave old output intact."""
        self.input.write_text("# header\n{a => }", encoding="utf-8")
        self.output.write_text("original", encoding="utf-8")
        result = self.convert()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Syntax error at line 2, column", result.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "original")

    def test_semantic_error_does_not_create_output(self) -> None:
        """Report unknown constants before opening the destination file."""
        self.input.write_text("?(missing)", encoding="utf-8")
        result = self.convert()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unknown constant", result.stderr)
        self.assertFalse(self.output.exists())

    def test_missing_input_file_is_reported(self) -> None:
        """Provide a file error if the requested input is missing."""
        result = self.convert()
        self.assertEqual(result.returncode, 1)
        self.assertIn("File error:", result.stderr)
        self.assertFalse(self.output.exists())

    def test_arguments_and_help(self) -> None:
        """Require both flags and make help available on demand."""
        for flags in (("-i", str(self.input)), ("-o", str(self.output))):
            with self.subTest(flags=flags):
                missing = launch(*flags)
                self.assertEqual(missing.returncode, 2)
                self.assertIn("required", missing.stderr)
        help_result = launch("--help")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--input", help_result.stdout)
        self.assertIn("--output", help_result.stdout)
