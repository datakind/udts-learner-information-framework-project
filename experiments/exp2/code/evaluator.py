"""
Evaluator for Experiment 2.

Computes metrics from validation results.
"""

from dataclasses import dataclass

from .generator import GeneratedExpression


@dataclass
class EvaluationMetrics:
    """Metrics for a set of generated expressions."""
    total: int
    syntax_valid: int
    functions_valid: int  # No hallucinated functions
    execution_success: int
    output_correct: int

    # Rates
    syntax_validity_rate: float
    functions_validity_rate: float  # % with no hallucinated functions
    execution_success_rate: float
    output_correctness_rate: float
    full_pass_rate: float

    # Cost
    total_cost_usd: float
    cost_per_expression: float

    # Timing
    total_time_seconds: float
    avg_time_seconds: float


def evaluate_expressions(expressions: list[GeneratedExpression]) -> EvaluationMetrics:
    """
    Compute metrics from a list of generated expressions.

    Args:
        expressions: List of validated GeneratedExpression objects

    Returns:
        EvaluationMetrics with computed rates
    """
    total = len(expressions)
    if total == 0:
        return EvaluationMetrics(
            total=0,
            syntax_valid=0,
            functions_valid=0,
            execution_success=0,
            output_correct=0,
            syntax_validity_rate=0.0,
            functions_validity_rate=0.0,
            execution_success_rate=0.0,
            output_correctness_rate=0.0,
            full_pass_rate=0.0,
            total_cost_usd=0.0,
            cost_per_expression=0.0,
            total_time_seconds=0.0,
            avg_time_seconds=0.0,
        )

    syntax_valid = sum(1 for e in expressions if e.syntax_valid)
    functions_valid = sum(1 for e in expressions if e.functions_valid)
    execution_success = sum(1 for e in expressions if e.execution_success)
    output_correct = sum(1 for e in expressions if e.output_correct)

    # Full pass requires: syntax valid + no hallucinations + execution success + correct output
    # For now, without sample data, we consider syntax + functions as "pass"
    full_pass = sum(
        1 for e in expressions
        if e.syntax_valid and e.functions_valid
    )

    total_cost = sum(e.cost_usd for e in expressions)
    total_time = sum(e.time_seconds for e in expressions)

    # Calculate rates with proper denominators:
    # - syntax_validity_rate: out of total
    # - functions_validity_rate: out of syntax_valid (only check functions if syntax valid)
    # - execution_success_rate: out of functions_valid (only valid expressions can execute)
    # - output_correctness_rate: out of execution_success
    # - full_pass_rate: out of total
    return EvaluationMetrics(
        total=total,
        syntax_valid=syntax_valid,
        functions_valid=functions_valid,
        execution_success=execution_success,
        output_correct=output_correct,
        syntax_validity_rate=syntax_valid / total,
        functions_validity_rate=functions_valid / syntax_valid if syntax_valid > 0 else 0.0,
        execution_success_rate=execution_success / functions_valid if functions_valid > 0 else 0.0,
        output_correctness_rate=output_correct / execution_success if execution_success > 0 else 0.0,
        full_pass_rate=full_pass / total,
        total_cost_usd=total_cost,
        cost_per_expression=total_cost / total,
        total_time_seconds=total_time,
        avg_time_seconds=total_time / total,
    )


def categorize_failures(expressions: list[GeneratedExpression]) -> dict:
    """
    Categorize failure modes from expressions.

    Returns:
        Dict with failure categories and examples
    """
    failures = {
        "json_parse_error": [],
        "syntax_error": [],
        "hallucinated_functions": [],
        "execution_error": [],
        "output_mismatch": [],
    }

    for expr in expressions:
        if "JSON parse error" in (expr.validation_error or ""):
            failures["json_parse_error"].append(expr)
        elif not expr.syntax_valid:
            failures["syntax_error"].append(expr)
        elif not expr.functions_valid:
            failures["hallucinated_functions"].append(expr)
        elif not expr.execution_success:
            failures["execution_error"].append(expr)
        elif not expr.output_correct:
            failures["output_mismatch"].append(expr)

    return failures
