"""CLI entry point — `llm-eval run <test-cases.json>`.

The CLI runs in "replay" mode: it reads test cases that already include the
system's answers (an `actual` field), so it can grade a precomputed set of
responses without needing access to your model. This is the CI-friendly path:
your app writes responses to a file, CI grades them. For live grading, use the
Python API directly (see README).
"""
from __future__ import annotations

import argparse
import json
import sys

from .models import TestCase, Thresholds, RunResult
from .runner import EvalRunner
from .reporter import print_report, write_json_report, write_github_summary, exit_code


def _load_thresholds(path: str | None) -> Thresholds:
    if not path:
        # Sensible defaults if no criteria file supplied
        return Thresholds(accuracy=0.7, groundedness=0.8, latencyP95Ms=3000)
    with open(path) as f:
        data = json.load(f)
    # Accept either a flat thresholds object or a {thresholds: {...}} wrapper
    thresholds = data.get("thresholds", data)
    return Thresholds.model_validate(thresholds)


def _load_cases(path: str) -> tuple[list[TestCase], dict[str, RunResult]]:
    with open(path) as f:
        data = json.load(f)

    cases: list[TestCase] = []
    replays: dict[str, RunResult] = {}
    for raw in data:
        tc = TestCase.model_validate(raw)
        cases.append(tc)
        # Replay mode: the file already carries the system's answer
        actual = raw.get("actual")
        if actual is not None:
            replays[tc.id] = RunResult(
                answer=actual.get("answer", ""),
                context=actual.get("context") or tc.input.context,
                latency_ms=actual.get("latencyMs", actual.get("latency_ms", 0.0)),
                cost_usd=actual.get("costUsd", actual.get("cost_usd", 0.0)),
            )
    return cases, replays


def main() -> None:
    parser = argparse.ArgumentParser(prog="llm-eval", description="CI-native LLM eval runner")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="run an eval suite over a test-cases file")
    run_p.add_argument("test_cases", help="path to test-cases.json (with `actual` fields for replay)")
    run_p.add_argument("--thresholds", help="path to eval-criteria.json", default=None)
    run_p.add_argument("--suite", help="suite name", default="default")
    run_p.add_argument("--json-out", help="write a JSON report to this path", default=None)
    run_p.add_argument("--no-fail", action="store_true", help="always exit 0 (report only)")

    args = parser.parse_args()

    if args.command == "run":
        cases, replays = _load_cases(args.test_cases)

        missing = [c.id for c in cases if c.id not in replays]
        if missing:
            print(
                f"Error: {len(missing)} case(s) have no `actual` field for replay: {missing[:5]}\n"
                "Add an `actual` block per case, or use the Python API for live grading.",
                file=sys.stderr,
            )
            sys.exit(2)

        # Index-based replay: the runner iterates cases in order, so we hand
        # back the matching replay by consuming an iterator (robust to
        # duplicate questions, unlike a question->result lookup).
        replay_iter = iter(cases)

        def run_fn(_question: str, _context: str | None) -> RunResult:
            tc = next(replay_iter)
            return replays[tc.id]

        runner = EvalRunner(_load_thresholds(args.thresholds))
        report = runner.run(args.suite, cases, run_fn)

        print_report(report)
        write_github_summary(report)
        if args.json_out:
            write_json_report(report, args.json_out)

        sys.exit(0 if args.no_fail else exit_code(report))


if __name__ == "__main__":
    main()
