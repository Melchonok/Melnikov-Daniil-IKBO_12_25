"""Cover lexical forms, dictionary structure, and syntax errors."""

import unittest

from src.config14.parser import ConfigError, parse


class ParserTests(unittest.TestCase):
    """Verify the concrete syntax from the assignment."""

    def test_numeric_literals(self) -> None:
        """Accept integer, decimal, and exponential representations."""
        for literal in ("0", "-2", "3.", ".4", "-.5E+2", "6e-4", "2.50"):
            with self.subTest(literal=literal):
                self.assertEqual(parse(literal).children[0].data, "number")

    def test_comments_and_nested_dictionaries(self) -> None:
        """Skip both full-line and end-of-line comments."""
        parsed = parse("# head\n{outer => {inner => 1,}, empty => {}} # end")
        dictionary = parsed.children[0]
        self.assertEqual(dictionary.data, "dictionary")
        self.assertEqual(dictionary.children[0].children[1].data, "dictionary")

    def test_declaration_and_prefix_expression(self) -> None:
        """Parse a bound name, an addition, and a nested prefix expression."""
        parsed = parse("set base = 3; { total => ?(+ base (pow 2 3)) }")
        self.assertEqual(
            [child.data for child in parsed.children],
            ["declaration", "dictionary"],
        )

    def test_rejects_malformed_sources(self) -> None:
        """Locate missing delimiters, invalid names, and malformed numbers."""
        cases = (
            "",
            "{test => 1",
            "{test: 1}",
            "{test1 => 1}",
            "{Test => 1}",
            "set base = 1 {test => 2}",
            "{a => 1 b => 2}",
            "{a => ?(+ 1)}",
            "{a => ?(+ 1 2}",
            "3e+",
            "1 2",
        )
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, r"line \d+, column"):
                    parse(source)
