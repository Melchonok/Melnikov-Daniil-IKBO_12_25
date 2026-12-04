"""Evaluate the configuration tree and its compile-time constants."""

from collections.abc import Callable
from decimal import Context, Decimal, DecimalException, DivisionByZero
from decimal import localcontext
from operator import add

from lark import Token, Tree
from lark.tree import Meta
from lark.visitors import Interpreter

from .parser import ConfigError, parse


Value = Decimal | dict[str, "Value"]
Operation = Callable[[Decimal, Decimal], Decimal]
DECIMAL_PRECISION = 50


def source_error(location: Meta | Token, message: str) -> ConfigError:
    """Attach the position of a semantic error to its message."""
    return ConfigError(
        f"Error at line {location.line}, column {location.column}: {message}"
    )


def power(base: Decimal, exponent: Decimal) -> Decimal:
    """Raise a decimal value to a power, including a zero exponent."""
    if exponent.is_zero():
        return Decimal(1)
    return base ** exponent


def modulo(dividend: Decimal, divisor: Decimal) -> Decimal:
    """Return a remainder with the sign of the divisor."""
    if divisor.is_zero():
        raise DivisionByZero
    remainder = dividend % divisor
    if remainder and remainder.is_signed() != divisor.is_signed():
        remainder += divisor
    return remainder


FUNCTIONS: dict[str, Operation] = {"pow": power, "mod": modulo}


class Evaluator(Interpreter):
    """Walk values in order so declarations are visible to later expressions."""

    def __init__(self) -> None:
        """Create a fresh constant table for one document."""
        self.constants: dict[str, Value] = {}

    def start(self, tree: Tree) -> Value:
        """Evaluate declarations before the value emitted to XML."""
        *declarations, value = tree.children
        for declaration in declarations:
            self.visit(declaration)
        return self.visit(value)

    def declaration(self, tree: Tree) -> None:
        """Bind a name to the evaluated value of its initializer."""
        token, value = tree.children
        name = str(token)
        if name in self.constants:
            raise source_error(token, f"Duplicate constant {name!r}.")
        self.constants[name] = self.visit(value)

    def dictionary(self, tree: Tree) -> dict[str, Value]:
        """Evaluate entries in their original order and reject duplicate keys."""
        result: dict[str, Value] = {}
        for entry in tree.children:
            token, value = entry.children
            name = str(token)
            if name in result:
                raise source_error(token, f"Duplicate dictionary key {name!r}.")
            result[name] = self.visit(value)
        return result

    def number(self, tree: Tree) -> Decimal:
        """Preserve decimal literals without binary floating-point rounding."""
        token = tree.children[0]
        try:
            return Decimal(str(token))
        except DecimalException:
            raise source_error(token, "Number is out of range.") from None

    def reference(self, tree: Tree) -> Value:
        """Resolve a previously declared constant."""
        token = tree.children[0]
        name = str(token)
        try:
            return self.constants[name]
        except KeyError:
            raise source_error(token, f"Unknown constant {name!r}.") from None

    def calculation(self, tree: Tree) -> Value:
        """Evaluate the prefix expression inside the question-mark form."""
        return self.visit(tree.children[0])

    def addition(self, tree: Tree) -> Decimal:
        """Add the two operands of a prefix plus expression."""
        return self.calculate(tree, "+", add, *tree.children)

    def function(self, tree: Tree) -> Decimal:
        """Dispatch a named prefix operation."""
        token, left, right = tree.children
        name = str(token)
        operation = FUNCTIONS.get(name)
        if operation is None:
            raise source_error(token, f"Unknown operation {name!r}.")
        return self.calculate(tree, name, operation, left, right)

    def calculate(
        self,
        tree: Tree,
        name: str,
        operation: Operation,
        left: Tree,
        right: Tree,
    ) -> Decimal:
        """Evaluate numeric operands and report arithmetic errors."""
        a = self.visit(left)
        b = self.visit(right)
        if not isinstance(a, Decimal) or not isinstance(b, Decimal):
            raise source_error(tree.meta, f"{name!r} requires two numbers.")
        try:
            with localcontext(Context(prec=DECIMAL_PRECISION)):
                return operation(a, b)
        except DivisionByZero:
            raise source_error(tree.meta, "Division by zero.") from None
        except DecimalException as error:
            message = f"Cannot evaluate {name!r}: {type(error).__name__}."
            raise source_error(tree.meta, message) from None


def evaluate(text: str) -> Value:
    """Parse and evaluate one complete configuration document."""
    return Evaluator().visit(parse(text))
