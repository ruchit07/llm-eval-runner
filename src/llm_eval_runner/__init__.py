"""llm-eval-runner — CI-native eval framework for LLM features."""
from .models import (
    TestCase,
    TestCaseInput,
    Expected,
    Thresholds,
    RunResult,
    MetricResult,
    TestCaseResult,
    EvalReport,
)
from .runner import EvalRunner
from .reporter import print_report, write_json_report, write_github_summary, exit_code
from .evaluators import (
    evaluate_accuracy,
    evaluate_groundedness,
    evaluate_faithfulness,
    evaluate_latency,
    percentile,
)

__version__ = "1.0.0"

__all__ = [
    "TestCase",
    "TestCaseInput",
    "Expected",
    "Thresholds",
    "RunResult",
    "MetricResult",
    "TestCaseResult",
    "EvalReport",
    "EvalRunner",
    "print_report",
    "write_json_report",
    "write_github_summary",
    "exit_code",
    "evaluate_accuracy",
    "evaluate_groundedness",
    "evaluate_faithfulness",
    "evaluate_latency",
    "percentile",
]
