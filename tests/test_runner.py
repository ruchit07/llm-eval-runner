"""Tests for the EvalRunner end-to-end."""
from llm_eval_runner import (
    TestCase,
    TestCaseInput,
    Expected,
    Thresholds,
    RunResult,
    EvalRunner,
    exit_code,
)


def _cases():
    return [
        TestCase(
            id="tc-1",
            input=TestCaseInput(question="What is the capital of France?", context="Paris is the capital of France."),
            expected=Expected(answer="Paris", mustContain=["Paris"]),
        ),
        TestCase(
            id="tc-2",
            input=TestCaseInput(question="What is 2+2?", context="Two plus two equals four."),
            expected=Expected(answer="four", mustContain=["four"]),
        ),
    ]


def test_all_pass():
    answers = {
        "What is the capital of France?": RunResult(answer="Paris", context="Paris is the capital of France.", latency_ms=100),
        "What is 2+2?": RunResult(answer="four", context="Two plus two equals four.", latency_ms=120),
    }
    runner = EvalRunner(Thresholds(accuracy=0.4, groundedness=0.3, latencyP95Ms=1000))
    report = runner.run("test", _cases(), lambda q, ctx: answers[q], verbose=False)
    assert report.passed
    assert report.passed_count == 2
    assert exit_code(report) == 0


def test_failure_when_required_missing():
    answers = {
        "What is the capital of France?": RunResult(answer="I don't know", context="Paris is the capital of France.", latency_ms=100),
        "What is 2+2?": RunResult(answer="four", context="Two plus two equals four.", latency_ms=120),
    }
    runner = EvalRunner(Thresholds(accuracy=0.4, latencyP95Ms=1000))
    report = runner.run("test", _cases(), lambda q, ctx: answers[q], verbose=False)
    assert not report.passed
    assert report.failed_count == 1
    assert exit_code(report) == 1


def test_latency_percentiles_computed():
    answers = {
        "What is the capital of France?": RunResult(answer="Paris", latency_ms=100),
        "What is 2+2?": RunResult(answer="four", latency_ms=300),
    }
    runner = EvalRunner(Thresholds(accuracy=0.1, latencyP95Ms=5000))
    report = runner.run("test", _cases(), lambda q, ctx: answers[q], verbose=False)
    assert report.latency_p95 >= report.latency_p50


def test_cost_gate_fails_when_over_budget():
    answers = {
        "What is the capital of France?": RunResult(answer="Paris", latency_ms=100, cost_usd=0.05),
        "What is 2+2?": RunResult(answer="four", latency_ms=120, cost_usd=0.05),
    }
    runner = EvalRunner(Thresholds(accuracy=0.1, costPerQueryUsd=0.01))
    report = runner.run("test", _cases(), lambda q, ctx: answers[q], verbose=False)
    assert not report.passed  # avg cost 0.05 > 0.01 budget
