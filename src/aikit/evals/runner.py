"""Run cases against a target, repeat them to find flaky ones, and summarise the results."""

from __future__ import annotations

import importlib
import importlib.util
import math
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aikit.evals.cases import Case
from aikit.evals.checks import CheckResult, Judge, Reply, run_checks

Target = Callable[[Case], Any]
"""A target takes a Case and returns a Reply, a plain string, or a dict with
"output", "tool_calls", "usage" ({"input_tokens", "output_tokens"}) and "refused"."""


@dataclass(frozen=True)
class CaseResult:
    case: Case
    attempt: int
    passed: bool
    checks: list[CheckResult]
    latency_s: float
    reply: Reply | None = None
    error: str = ""


@dataclass(frozen=True)
class Summary:
    runs: int
    passed_runs: int
    pass_rate: float
    always_failed: list[str]
    flaky: list[str]
    latency_p50_s: float
    latency_p90_s: float
    input_tokens: int
    output_tokens: int
    cost_usd: float | None
    skipped_checks: int
    by_tag: dict[str, tuple[int, int]] = field(default_factory=dict)


def to_reply(raw: Any) -> Reply:
    if isinstance(raw, Reply):
        return raw
    if isinstance(raw, str):
        return Reply(output=raw)
    if isinstance(raw, dict):
        usage = raw.get("usage") or {}
        return Reply(
            output=str(raw.get("output", "")),
            tool_calls=list(raw.get("tool_calls") or []),
            input_tokens=int(usage.get("input_tokens", 0)),
            output_tokens=int(usage.get("output_tokens", 0)),
            refused=bool(raw.get("refused", False)),
        )
    raise TypeError(f"target returned {type(raw).__name__}; expected Reply, str or dict")


def run_case(
    case: Case, target: Target, attempt: int = 1, judge: Judge | None = None
) -> CaseResult:
    started = time.perf_counter()
    try:
        reply = to_reply(target(case))
    except Exception as error:  # a crashing target is a failed case, not a crashed run
        elapsed = time.perf_counter() - started
        message = f"{type(error).__name__}: {error}"
        return CaseResult(case, attempt, False, [], elapsed, None, message)
    elapsed = time.perf_counter() - started
    checks = run_checks(case, reply, judge)
    passed = all(check.passed for check in checks)
    return CaseResult(case, attempt, passed, checks, elapsed, reply)


def run_suite(
    cases: list[Case],
    target: Target,
    *,
    repeat: int = 1,
    workers: int = 1,
    judge: Judge | None = None,
) -> list[CaseResult]:
    """Run every case `repeat` times. Results keep case order, then attempt order."""
    if repeat < 1 or workers < 1:
        raise ValueError("repeat and workers must be at least 1")
    jobs = [(case, attempt) for case in cases for attempt in range(1, repeat + 1)]

    def work(job: tuple[Case, int]) -> CaseResult:
        return run_case(job[0], target, job[1], judge)

    if workers == 1:
        return [work(job) for job in jobs]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(work, jobs))


def _percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(percent / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(
    results: list[CaseResult],
    price_in_per_mtok: float | None = None,
    price_out_per_mtok: float | None = None,
) -> Summary:
    outcomes: dict[str, set[bool]] = {}
    by_tag: dict[str, list[int]] = {}
    for result in results:
        outcomes.setdefault(result.case.id, set()).add(result.passed)
        for tag in result.case.tags:
            counts = by_tag.setdefault(tag, [0, 0])
            counts[0] += int(result.passed)
            counts[1] += 1
    input_tokens = sum(r.reply.input_tokens for r in results if r.reply)
    output_tokens = sum(r.reply.output_tokens for r in results if r.reply)
    cost = None
    if price_in_per_mtok is not None and price_out_per_mtok is not None:
        cost = (input_tokens * price_in_per_mtok + output_tokens * price_out_per_mtok) / 1_000_000
    latencies = [r.latency_s for r in results]
    passed_runs = sum(r.passed for r in results)
    return Summary(
        runs=len(results),
        passed_runs=passed_runs,
        pass_rate=passed_runs / len(results) if results else 0.0,
        always_failed=[cid for cid, seen in outcomes.items() if seen == {False}],
        flaky=[cid for cid, seen in outcomes.items() if seen == {True, False}],
        latency_p50_s=_percentile(latencies, 50),
        latency_p90_s=_percentile(latencies, 90),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        skipped_checks=sum(c.skipped for r in results for c in r.checks),
        by_tag={tag: (counts[0], counts[1]) for tag, counts in sorted(by_tag.items())},
    )


def load_target(spec: str) -> Target:
    """Load "path/to/file.py:function" or "package.module:function"."""
    module_part, _, function_name = spec.rpartition(":")
    if not module_part or not function_name:
        raise ValueError(
            f"target must look like 'file.py:function' or 'module:function', got {spec!r}"
        )
    if module_part.endswith(".py") or Path(module_part).is_file():
        path = Path(module_part).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"target file not found: {path}")
        module_spec = importlib.util.spec_from_file_location(f"aikit_target_{path.stem}", path)
        if module_spec is None or module_spec.loader is None:
            raise ImportError(f"cannot load {path}")
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
    else:
        module = importlib.import_module(module_part)
    target = getattr(module, function_name, None)
    if not callable(target):
        raise AttributeError(f"{module_part} has no function named {function_name!r}")
    return target
