"""
JSONata expression validator.

Validates syntax of generated expressions using jsonata-python (pure Python).
Also checks for hallucinated (non-existent) function calls.
"""

import re

from .generator import GeneratedExpression
from .config import ALLOWED_FUNCTIONS

# Import jsonata library
try:
    import jsonata
    JSONATA_AVAILABLE = True
except ImportError:
    JSONATA_AVAILABLE = False


def validate_syntax(expression: str) -> tuple[bool, str | None]:
    """
    Validate JSONata syntax.

    Uses jsonata-python library for parsing.

    Returns:
        (is_valid, error_message)
    """
    if not expression or not expression.strip():
        return False, "Empty expression"

    if not JSONATA_AVAILABLE:
        # Fall back to basic bracket checking
        return _validate_basic(expression)

    try:
        # jsonata.Jsonata() will raise an exception if syntax is invalid
        jsonata.Jsonata(expression)
        return True, None
    except Exception as e:
        return False, str(e)


def _validate_basic(expression: str) -> tuple[bool, str | None]:
    """
    Basic syntax validation fallback.

    Checks for balanced brackets and basic structure.
    Used when jsonata-python is not installed.
    """
    if not expression or not expression.strip():
        return False, "Empty expression"

    # Check for balanced brackets/parens
    brackets = {'(': ')', '[': ']', '{': '}'}
    stack = []
    in_string = False
    string_char = None
    escape_next = False

    for i, char in enumerate(expression):
        if escape_next:
            escape_next = False
            continue
        if char == '\\':
            escape_next = True
            continue

        # Handle string literals
        if char in ('"', "'", '`') and not in_string:
            in_string = True
            string_char = char
            continue
        if char == string_char and in_string:
            in_string = False
            string_char = None
            continue
        if in_string:
            continue

        if char in brackets:
            stack.append(brackets[char])
        elif char in brackets.values():
            if not stack or stack.pop() != char:
                return False, f"Unbalanced bracket at position {i}: '{char}'"

    if stack:
        return False, f"Unclosed bracket, expecting: {stack[-1]}"

    if in_string:
        return False, "Unclosed string literal"

    return True, None


def validate_execution(
    expression: str,
    sample_input: dict,
    expected_output: str | None = None,
) -> tuple[bool, str | None, any]:
    """
    Execute expression against sample data.

    Args:
        expression: JSONata expression
        sample_input: Sample source data as dict
        expected_output: Optional expected result for validation

    Returns:
        (success, error_message, actual_output)
    """
    if not JSONATA_AVAILABLE:
        return None, "jsonata-python not installed", None

    try:
        expr = jsonata.Jsonata(expression)
        result = expr.evaluate(sample_input)

        if expected_output is not None:
            # Compare outputs
            if str(result) == str(expected_output):
                return True, None, result
            else:
                return False, f"Output mismatch: expected {expected_output}, got {result}", result

        return True, None, result

    except Exception as e:
        return False, str(e), None


def extract_function_calls(expression: str) -> list[str]:
    """
    Extract all function calls ($functionName) from a JSONata expression.

    Returns:
        List of function names including the $ prefix (e.g., ["$lookup", "$countryToISO"])
    """
    # Match $functionName followed by ( but not inside strings
    # This is a simplified regex - won't handle all edge cases but good enough
    pattern = r'\$([a-zA-Z_][a-zA-Z0-9_]*)\s*\('
    matches = re.findall(pattern, expression)
    return [f"${m}" for m in matches]


def check_hallucinated_functions(expression: str) -> list[str]:
    """
    Check for function calls that aren't in the allowed list.

    Returns:
        List of hallucinated function names (empty if all functions are valid)
    """
    used_functions = extract_function_calls(expression)
    hallucinated = [f for f in used_functions if f not in ALLOWED_FUNCTIONS]
    return hallucinated


def validate_expression(
    expr: GeneratedExpression,
    sample_input: dict | None = None
) -> GeneratedExpression:
    """
    Run full validation on a generated expression.

    Checks:
    1. Syntax validity (JSONata parses without error)
    2. Function hallucination (only allowed functions used)
    3. Execution success (if sample input provided)

    Updates the expression object with validation results.
    """
    # Syntax validation
    syntax_valid, syntax_error = validate_syntax(expr.jsonata_expression)
    expr.syntax_valid = syntax_valid

    if not syntax_valid:
        expr.validation_error = syntax_error
        expr.execution_success = False
        expr.output_correct = False
        return expr

    # Check for hallucinated functions
    hallucinated = check_hallucinated_functions(expr.jsonata_expression)
    if hallucinated:
        expr.functions_valid = False
        expr.validation_error = f"Hallucinated functions: {', '.join(hallucinated)}"
        # Still syntax valid, but would fail at runtime
        expr.execution_success = False
        expr.output_correct = False
        return expr
    else:
        expr.functions_valid = True

    # Execution validation (if sample input provided)
    if sample_input:
        exec_success, exec_error, output = validate_execution(
            expr.jsonata_expression,
            sample_input
        )
        expr.execution_success = exec_success
        if exec_error:
            expr.validation_error = exec_error
    else:
        # Syntax is valid and no hallucinations, but we haven't tested execution
        expr.execution_success = None
        expr.output_correct = None

    return expr
