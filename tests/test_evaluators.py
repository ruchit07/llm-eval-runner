"""Tests for the individual evaluators."""
from llm_eval_runner import (
    TestCase,
    TestCaseInput,
    Expected,
    RunResult,
    evaluate_accuracy,
    evaluate_groundedness,
    evaluate_faithfulness,
    evaluate_latency,
    percentile,
)


def _tc(question="What is the capital of France?", answer="Paris is the capital of France", **expected):
    return TestCase(
        id="tc-1",
        input=TestCaseInput(question=question),
        expected=Expected(answer=answer, **expected),
    )


class TestAccuracy:
    def test_high_score_for_equivalent_answer(self):
        r = evaluate_accuracy(_tc(), RunResult(answer="The capital of France is Paris"))
        assert r.score >= 0.5
        assert r.passed

    def test_low_score_for_unrelated(self):
        r = evaluate_accuracy(_tc(), RunResult(answer="The weather is nice today"))
        assert r.score < 0.5
        assert not r.passed

    def test_fails_on_missing_required(self):
        tc = TestCase(id="x", input=TestCaseInput(question="q"), expected=Expected(mustContain=["Paris"]))
        r = evaluate_accuracy(tc, RunResult(answer="I do not know"))
        assert not r.passed

    def test_fails_on_prohibited(self):
        tc = TestCase(id="x", input=TestCaseInput(question="q"), expected=Expected(mustNotContain=["I do not know"]))
        r = evaluate_accuracy(tc, RunResult(answer="I do not know the answer"))
        assert not r.passed


class TestGroundedness:
    def test_grounded_answer(self):
        ctx = "Paris is the capital and largest city of France, located in the north."
        r = evaluate_groundedness(RunResult(answer="Paris is the capital of France", context=ctx), 0.7)
        assert r.score >= 0.7
        assert r.passed

    def test_no_context_fails(self):
        r = evaluate_groundedness(RunResult(answer="Paris is the capital"), 0.7)
        assert r.score == 0.0
        assert not r.passed

    def test_faithfulness_present(self):
        ctx = "The product launched in 2024 with three tiers."
        r = evaluate_faithfulness(RunResult(answer="The product launched in 2024", context=ctx), 0.7)
        assert r.metric == "faithfulness"


class TestLatency:
    def test_within_threshold(self):
        r = evaluate_latency(500, 1000)
        assert r.passed
        assert r.score == 1.0

    def test_exceeds_threshold(self):
        r = evaluate_latency(2500, 1000)
        assert not r.passed
        assert r.score < 1.0


class TestPercentile:
    def test_p50(self):
        assert percentile([1, 2, 3, 4, 5], 50) == 3

    def test_empty(self):
        assert percentile([], 95) == 0.0
