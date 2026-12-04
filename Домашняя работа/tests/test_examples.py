"""Verify the documented configurations and their expected XML fields."""

import unittest
from pathlib import Path
from xml.etree import ElementTree as xml

from src.config14.evaluator import evaluate
from src.config14.xml_writer import to_xml


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def convert_example(filename: str) -> xml.Element:
    """Evaluate an example file and parse the serialized XML."""
    source = (EXAMPLES / filename).read_text(encoding="utf-8")
    return xml.fromstring(to_xml(evaluate(source)))


class ExampleTests(unittest.TestCase):
    """Cover the web server and greenhouse examples."""

    def test_webserver(self) -> None:
        """Check computed port, queue, and reused capacity settings."""
        root = convert_example("webserver.cfg")
        self.assertEqual(root.findtext("server/port"), "8080")
        self.assertEqual(root.findtext("server/queue"), "8")
        self.assertEqual(root.findtext("server/limits/timeout"), "25")
        self.assertEqual(root.findtext("metrics/bucket"), "2")

    def test_greenhouse(self) -> None:
        """Check the bed count, watering schedule, and empty reserve."""
        root = convert_example("greenhouse.cfg")
        self.assertEqual(root.findtext("greenhouse/beds"), "16")
        self.assertEqual(root.findtext("greenhouse/schedule/day"), "1")
        self.assertEqual(root.findtext("greenhouse/schedule/minimum"), "-0.5")
        self.assertIsNotNone(root.find("reserve"))
