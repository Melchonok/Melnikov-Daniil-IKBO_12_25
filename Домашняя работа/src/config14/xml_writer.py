"""Convert evaluated configuration values to UTF-8 XML."""

from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as xml

from .evaluator import Value


def fill(element: xml.Element, value: Value) -> None:
    """Write a number or add an element for each dictionary entry."""
    if isinstance(value, Decimal):
        element.text = str(value)
        return
    for name, child in value.items():
        fill(xml.SubElement(element, name), child)


def to_xml(value: Value) -> bytes:
    """Serialize a root value inside the config element."""
    root = xml.Element("config")
    fill(root, value)
    xml.indent(root, space="  ")
    return xml.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def write_xml(path: Path, content: bytes) -> None:
    """Replace the output file only after the new XML is fully written."""
    temporary = None
    try:
        with NamedTemporaryFile(
            dir=path.parent, prefix=".config14-", delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
