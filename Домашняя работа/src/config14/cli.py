"""Read files and report translation errors through the command line."""

import sys
from argparse import ArgumentParser
from pathlib import Path

from .evaluator import evaluate
from .parser import ConfigError
from .xml_writer import to_xml, write_xml


def build_parser() -> ArgumentParser:
    """Define the two required paths understood by the command line."""
    parser = ArgumentParser(
        description="Translate a variant 14 configuration file to XML.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "-i", "--input", required=True, type=Path, help="input text file"
    )
    parser.add_argument(
        "-o", "--output", required=True, type=Path, help="output XML file"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Translate a file and return the process exit status."""
    options = build_parser().parse_args(argv)
    try:
        source = options.input.read_text(encoding="utf-8-sig")
        write_xml(options.output, to_xml(evaluate(source)))
    except ConfigError as error:
        print(f"{options.input}: {error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as error:
        print(f"File error: {error}", file=sys.stderr)
        return 1
    except RecursionError:
        print("Error: too many nested values or expressions.", file=sys.stderr)
        return 1
    return 0
