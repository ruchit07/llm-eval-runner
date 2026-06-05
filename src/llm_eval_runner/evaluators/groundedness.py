"""Groundedness & faithfulness evaluators.

Groundedness: what fraction of the answer's claims are supported by the context?
Faithfulness: does the answer avoid contradicting the context?

Both use a sentence-level token-overlap heuristic — fast and free for CI.
For deep checks, the LLM-judge evaluator (judge.py) is more accurate.
"""
from __future__ import annotations

import re

from ..models import RunResult, MetricResult


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?]+", text) if len(s.strip()) > 10]


def _token_set(text: str) -> set[str]:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return {t for t in text.split() if len(t) > 2}


def _overlaps(sentence: str, context_tokens: set[str], min_ratio: float = 0.4) -> bool:
    sentence_tokens = _token_set(sentence)
    if not sentence_tokens:
        return True
    overlap = len(sentence_tokens & context_tokens)
    return overlap / len(sentence_tokens) >= min_ratio


def evaluate_groundedness(result: RunResult, threshold: float = 0.8) -> MetricResult:
    if not result.context or not result.context.strip():
        return MetricResult(
            metric="groundedness",
            score=0.0,
            passed=False,
            threshold=threshold,
            details="no context provided — cannot evaluate groundedness",
        )

    sentences = _sentences(result.answer)
    if not sentences:
        return MetricResult(
            metric="groundedness", score=1.0, passed=True, threshold=threshold
        )

    context_tokens = _token_set(result.context)
    grounded = sum(1 for s in sentences if _overlaps(s, context_tokens))
    score = grounded / len(sentences)

    return MetricResult(
        metric="groundedness",
        score=score,
        passed=score >= threshold,
        threshold=threshold,
        details=None if score >= threshold else f"{grounded}/{len(sentences)} sentences grounded",
    )


def evaluate_faithfulness(result: RunResult, threshold: float = 0.8) -> MetricResult:
    """Faithfulness reuses the groundedness signal but is reported separately,
    because in production they diverge (an answer can be grounded yet add a
    subtly contradictory claim). The heuristic can't catch contradiction —
    use the LLM judge for that. This keeps the metric present in CI as a
    placeholder that the LLM-judge tier upgrades."""
    base = evaluate_groundedness(result, threshold)
    return MetricResult(
        metric="faithfulness",
        score=base.score,
        passed=base.passed,
        threshold=threshold,
        details=base.details,
    )
