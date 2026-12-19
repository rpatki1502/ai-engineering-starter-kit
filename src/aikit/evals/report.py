"""Write eval results as Markdown (for people and PR comments) and JSON (for tools)."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from aikit.evals.runner import CaseResult, Summary


def _money(value: float | None) -> str:
    return "not priced (pass --price-in and --price-out)" if value is None else f"${value:.4f}"


def to_markdown(summary: Summary, results: list[CaseResult], title: str) -> str:
    lines = [
        f"# {title}",
        "",
        f"**{summary.pass_rate:.0%} passed** ({summary.passed_runs} of {summary.runs} runs)",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Latency p50 / p90 | {summary.latency_p50_s:.2f} s / {summary.latency_p90_s:.2f} s |",
        f"| Tokens in / out | {summary.input_tokens:,} / {summary.output_tokens:,} |",
        f"| Cost | {_money(summary.cost_usd)} |",
        f"| Skipped checks | {summary.skipped_checks} |",
    ]
    if summary.flaky:
        lines += ["", "## Flaky cases (passed on some runs, failed on others)", ""]
        lines += [f"- `{case_id}`" for case_id in summary.flaky]
    failures = [r for r in results if not r.passed]
    if failures:
        lines += ["", "## Failures", "", "| Case | Run | What failed |", "|---|---|---|"]
        for result in failures:
            reasons = result.error or "; ".join(
                f"{check.check}: {check.detail}" for check in result.checks if not check.passed
            )
            reasons = reasons.replace("|", "\\|").replace("\n", " ")
            lines.append(f"| `{result.case.id}` | {result.attempt} | {reasons} |")
    if summary.by_tag:
        lines += ["", "## By tag", "", "| Tag | Passed |", "|---|---|"]
        for tag, (passed, total) in summary.by_tag.items():
            lines.append(f"| {tag} | {passed} of {total} |")
    return "\n".join(lines) + "\n"


def to_json(summary: Summary, results: list[CaseResult]) -> str:
    def result_dict(result: CaseResult) -> dict[str, Any]:
        return {
            "id": result.case.id,
            "attempt": result.attempt,
            "passed": result.passed,
            "latency_s": round(result.latency_s, 4),
            "error": result.error,
            "checks": [asdict(check) for check in result.checks],
            "output": result.reply.output if result.reply else None,
            "tool_calls": result.reply.tool_calls if result.reply else None,
        }

    payload = {"summary": asdict(summary), "results": [result_dict(r) for r in results]}
    return json.dumps(payload, indent=2, ensure_ascii=False)
