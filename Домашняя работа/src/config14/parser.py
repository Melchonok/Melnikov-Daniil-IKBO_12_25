"""Parse the configuration language with the Lark grammar."""

from pathlib import Path

from lark import Lark, Tree
from lark.exceptions import UnexpectedInput


class ConfigError(Exception):
    """Report a source error with its location."""


GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark(
    GRAMMAR.read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=True,
    maybe_placeholders=False,
)


def parse(text: str) -> Tree:
    """Parse declarations and a single value or raise a located error."""
    try:
        return PARSER.parse(text)
    except UnexpectedInput as error:
        position = f"line {error.line}, column {error.column}"
        context = error.get_context(text).rstrip()
        message = f"Syntax error at {position}.\n{context}"
        raise ConfigError(message.rstrip()) from None
