"""Latency evaluator and percentile helper."""
from __future__ import annotations

import math

from ..models import MetricResult


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    # Nearest-rank method (ceil) — matches the TS/blueprint implementation
    idx = max(0, math.ceil((p / 100.0) * len(ordered)) - 1)
    return ordered[min(idx, len(ordered) - 1)]


def evaluate_latency(latency_ms: float, threshold_ms: float) -> MetricResult:
    # 1.0 at/below threshold, linear decay to 0 at 2x threshold
    over = max(0.0, latency_ms - threshold_ms)
    score = max(0.0, 1.0 - over / threshold_ms) if threshold_ms > 0 else 0.0
    return MetricResult(
        metric="latency",
        score=score,
        passed=latency_ms <= threshold_ms,
        threshold=threshold_ms,
        details=None if latency_ms <= threshold_ms else f"{latency_ms:.0f}ms > {threshold_ms:.0f}ms",
    )
