"""The eval runner — orchestrates evaluators over a suite of test cases."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Callable

from .models import TestCase, Thresholds, RunResult, TestCaseResult, EvalReport
from .evaluators import (
    evaluate_accuracy,
    evaluate_groundedness,
    evaluate_faithfulness,
    evaluate_latency,
    percentile,
)

# The function the user supplies: given (question, context) -> RunResult
RunFn = Callable[[str, "str | None"], RunResult]


class EvalRunner:
    def __init__(self, thresholds: Thresholds):
        self.thresholds = thresholds

    def run(
        self,
        suite_name: str,
        test_cases: list[TestCase],
        run_fn: RunFn,
        verbose: bool = True,
    ) -> EvalReport:
        run_id = str(uuid.uuid4())
        results: list[TestCaseResult] = []

        if verbose:
            print(f"\n[evals] Running suite '{suite_name}' ({len(test_cases)} cases)\n")

        for tc in test_cases:
            run_result = run_fn(tc.input.question, tc.input.context)
            metrics = []

            if self.thresholds.accuracy is not None or tc.expected.answer:
                metrics.append(
                    evaluate_accuracy(tc, run_result, self.thresholds.accuracy or 0.5)
                )
            if self.thresholds.groundedness is not None:
                metrics.append(
                    evaluate_groundedness(run_result, self.thresholds.groundedness)
                )
            if self.thresholds.faithfulness is not None:
                metrics.append(
                    evaluate_faithfulness(run_result, self.thresholds.faithfulness)
                )
            if self.thresholds.latency_p95_ms is not None:
                metrics.append(
                    evaluate_latency(run_result.latency_ms, self.thresholds.latency_p95_ms)
                )

            passed = all(m.passed for m in metrics)
            if verbose:
                icon = "✓" if passed else "✗"
                print(f"  {icon} {tc.id} ({run_result.latency_ms:.0f}ms)")
                if not passed:
                    for m in metrics:
                        if not m.passed:
                            print(f"      ↳ {m.metric}: {m.details or f'{m.score:.3f} < {m.threshold}'}")

            results.append(
                TestCaseResult(
                    test_case_id=tc.id,
                    question=tc.input.question,
                    answer=run_result.answer,
                    metrics=metrics,
                    latency_ms=run_result.latency_ms,
                    cost_usd=run_result.cost_usd,
                    passed=passed,
                )
            )

        # Aggregate
        metric_names = {m.metric for r in results for m in r.metrics}
        aggregated: dict[str, dict] = {}
        for name in metric_names:
            per_case = [m for r in results for m in r.metrics if m.metric == name]
            scores = [m.score for m in per_case]
            mean = sum(scores) / len(scores) if scores else 0.0
            thr = per_case[0].threshold if per_case else 0.0
            # A metric passes in aggregate iff every case passed it. This is
            # correct for all metrics (including latency, whose threshold is in
            # ms, not a 0–1 score) and pinpoints which metric caused failures.
            aggregated[name] = {"mean": mean, "passed": all(m.passed for m in per_case), "threshold": thr}

        latencies = [r.latency_ms for r in results]
        passed_count = sum(1 for r in results if r.passed)
        total = len(results)

        # Cost gate (separate from per-case metrics)
        total_cost = sum(r.cost_usd for r in results)
        cost_ok = True
        if self.thresholds.cost_per_query_usd is not None and total > 0:
            avg_cost = total_cost / total
            cost_ok = avg_cost <= self.thresholds.cost_per_query_usd

        return EvalReport(
            suite_name=suite_name,
            run_id=run_id,
            passed=(passed_count == total) and cost_ok,
            total=total,
            passed_count=passed_count,
            failed_count=total - passed_count,
            pass_rate=passed_count / total if total else 0.0,
            metrics=aggregated,
            latency_p50=percentile(latencies, 50),
            latency_p95=percentile(latencies, 95),
            latency_p99=percentile(latencies, 99),
            total_cost_usd=total_cost,
            results=results,
            run_at=datetime.now(timezone.utc).isoformat(),
        )
