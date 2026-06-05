"""Accuracy evaluator — token-level F1 overlap (the SQuAD metric)."""
from __future__ import annotations

import re

from ..models import TestCase, RunResult, MetricResult


def _normalise(text: str) -> list[str]:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return [t for t in text.split() if t]


def _f1(prediction: str, ground_truth: str) -> float:
    """Token-level F1 — harmonic mean of precision and recall over shared tokens."""
    pred_tokens = _normalise(prediction)
    truth_tokens = _normalise(ground_truth)

    if not pred_tokens or not truth_tokens:
        return 1.0 if pred_tokens == truth_tokens else 0.0

    common = 0
    truth_counts: dict[str, int] = {}
    for t in truth_tokens:
        truth_counts[t] = truth_counts.get(t, 0) + 1
    for t in pred_tokens:
        if truth_counts.get(t, 0) > 0:
            common += 1
            truth_counts[t] -= 1

    if common == 0:
        return 0.0

    precision = common / len(pred_tokens)
    recall = common / len(truth_tokens)
    return 2 * precision * recall / (precision + recall)


def evaluate_accuracy(
    test_case: TestCase, result: RunResult, threshold: float = 0.5
) -> MetricResult:
    answer = result.answer
    score = 1.0
    issues: list[str] = []

    if test_case.expected.answer:
        score = _f1(answer, test_case.expected.answer)
        if score < threshold:
            issues.append(f"F1 {score:.2f} < threshold {threshold}")

    lower_answer = answer.lower()
    for must in test_case.expected.must_contain:
        if must.lower() not in lower_answer:
            score = min(score, 0.0)
            issues.append(f'missing required: "{must}"')

    for must_not in test_case.expected.must_not_contain:
        if must_not.lower() in lower_answer:
            score = min(score, 0.0)
            issues.append(f'contains prohibited: "{must_not}"')

    return MetricResult(
        metric="accuracy",
        score=score,
        passed=score >= threshold,
        threshold=threshold,
        details="; ".join(issues) if issues else None,
    )
