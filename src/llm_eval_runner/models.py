"""Core data models for the eval framework."""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class Expected(BaseModel):
    answer: Optional[str] = None
    must_contain: list[str] = Field(default_factory=list, alias="mustContain")
    must_not_contain: list[str] = Field(default_factory=list, alias="mustNotContain")

    model_config = {"populate_by_name": True}


class TestCaseInput(BaseModel):
    question: str
    context: Optional[str] = None


class TestCase(BaseModel):
    id: str
    input: TestCaseInput
    expected: Expected = Field(default_factory=Expected)


class Thresholds(BaseModel):
    accuracy: Optional[float] = None
    groundedness: Optional[float] = None
    faithfulness: Optional[float] = None
    latency_p95_ms: Optional[float] = Field(default=None, alias="latencyP95Ms")
    cost_per_query_usd: Optional[float] = Field(default=None, alias="costPerQueryUsd")

    model_config = {"populate_by_name": True}


class RunResult(BaseModel):
    """What the system-under-test returns for one test case."""
    answer: str
    context: Optional[str] = None
    latency_ms: float = 0.0
    cost_usd: float = 0.0


class MetricResult(BaseModel):
    metric: str
    score: float
    passed: bool
    threshold: float
    details: Optional[str] = None


class TestCaseResult(BaseModel):
    test_case_id: str
    question: str
    answer: str
    metrics: list[MetricResult]
    latency_ms: float
    cost_usd: float
    passed: bool


class EvalReport(BaseModel):
    suite_name: str
    run_id: str
    passed: bool
    total: int
    passed_count: int
    failed_count: int
    pass_rate: float
    metrics: dict[str, dict]  # metric -> {mean, passed, threshold}
    latency_p50: float
    latency_p95: float
    latency_p99: float
    total_cost_usd: float
    results: list[TestCaseResult]
    run_at: str
