"""Verify constants, arithmetic, and nested computed values."""

import unittest
from decimal import Decimal

from src.config14.evaluator import evaluate
from src.config14.parser import ConfigError


class EvaluatorTests(unittest.TestCase):
    """Cover both successful translations and semantic errors."""

    def test_numeric_value_and_decimal_sum(self) -> None:
        """Preserve a literal and add fractions using decimal arithmetic."""
        self.assertEqual(evaluate("-.5E+2"), Decimal("-50"))
        self.assertEqual(evaluate("?(+ .1 .2)"), Decimal(".3"))

    def test_const_declarations_resolve_in_order(self) -> None:
        """Use an earlier constant in a later declaration and final value."""
        text = "set base = 5; set next = ?(+ base 1); {value => ?(next)}"
        self.assertEqual(evaluate(text), {"value": Decimal(6)})

    def test_dictionary_can_be_a_constant(self) -> None:
        """Reuse a nested dictionary, including an empty dictionary."""
        text = "set base = {nested => {value => 2}, empty => {}}; ?(base)"
        expected = {"nested": {"value": Decimal(2)}, "empty": {}}
        self.assertEqual(evaluate(text), expected)

    def test_nested_prefix_operations(self) -> None:
        """Combine power and modulo using both nested notations."""
        text = "{ total => ?(+ (pow 2 3) ?(mod 11 4)) }"
        self.assertEqual(evaluate(text), {"total": Decimal(11)})

    def test_power_and_signed_modulo(self) -> None:
        """Allow negative exponents and follow the sign of the divisor."""
        cases = (
            ("?(pow 2 -2)", ".25"),
            ("?(pow 0 0)", "1"),
            ("?(mod -7 4)", "1"),
            ("?(mod 7 -4)", "-1"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(evaluate(source), Decimal(expected))

    def test_operator_names_can_be_constant_names(self) -> None:
        """Use lowercase names even if they match a function name."""
        self.assertEqual(evaluate("set pow = 2; ?(pow)"), Decimal(2))

    def test_semantic_errors_have_positions(self) -> None:
        """Reject undefined names, duplicates, and invalid arithmetic."""
        cases = (
            ("?(unknown)", "Unknown constant"),
            ("set a = ?(b); set b = 1; ?(a)", "Unknown constant"),
            ("set a = 1; set a = 2; ?(a)", "Duplicate constant"),
            ("{a => 1, a => 2}", "Duplicate dictionary key"),
            ("?(min 1 2)", "Unknown operation"),
            ("set a = {}; ?(+ a 1)", "requires two numbers"),
            ("?(mod 8 0)", "Division by zero"),
            ("?(pow -2 .5)", "Cannot evaluate"),
        )
        for source, pattern in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, pattern) as error:
                    evaluate(source)
                self.assertRegex(str(error.exception), r"line \d+, column")
