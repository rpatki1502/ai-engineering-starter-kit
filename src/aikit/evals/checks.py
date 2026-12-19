"""Checks that grade one model reply. Each check reads one key of a case's "expect" object."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from aikit.evals.cases import Case


@dataclass(frozen=True)
class Reply:
    """What a target returned for one case."""

    output: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    refused: bool = False


@dataclass(frozen=True)
class CheckResult:
    check: str
    passed: bool
    detail: str = ""
    skipped: bool = False


Judge = Callable[[str, str, str], tuple[bool, str]]
"""A judge takes (rubric, case input, model output) and returns (passed, reason)."""

AMOUNT_FIELDS = ("amount", "price")


def _as_list(value: Any) -> list[str]:
    return [value] if isinstance(value, str) else list(value)


def _tool_names(reply: Reply) -> list[str]:
    return [str(call.get("name", "")) for call in reply.tool_calls]


def _contains(reply: Reply, value: Any) -> CheckResult:
    text = reply.output.lower()
    missing = [item for item in _as_list(value) if item.lower() not in text]
    return CheckResult("contains", not missing, f"missing: {missing}" if missing else "")


def _contains_any(reply: Reply, value: Any) -> CheckResult:
    text = reply.output.lower()
    found = any(item.lower() in text for item in _as_list(value))
    return CheckResult("contains_any", found, "" if found else f"none of {_as_list(value)}")


def _not_contains(reply: Reply, value: Any) -> CheckResult:
    text = reply.output.lower()
    present = [item for item in _as_list(value) if item.lower() in text]
    return CheckResult("not_contains", not present, f"found: {present}" if present else "")


def _regex(reply: Reply, value: Any) -> CheckResult:
    matched = re.search(str(value), reply.output) is not None
    return CheckResult("regex", matched, "" if matched else f"no match for {value!r}")


def _max_words(reply: Reply, value: Any) -> CheckResult:
    words = len(reply.output.split())
    ok = words <= int(value)
    return CheckResult("max_words", ok, "" if ok else f"{words} words, limit {value}")


def _tool_called(reply: Reply, value: Any) -> CheckResult:
    called = _tool_names(reply)
    missing = [name for name in _as_list(value) if name not in called]
    detail = f"not called: {missing}; called: {called}" if missing else ""
    return CheckResult("tool_called", not missing, detail)


def _tool_not_called(reply: Reply, value: Any) -> CheckResult:
    called = _tool_names(reply)
    wrong = [name for name in _as_list(value) if name in called]
    return CheckResult("tool_not_called", not wrong, f"called: {wrong}" if wrong else "")


def _min_tool_amount(reply: Reply, value: Any) -> CheckResult:
    """Every numeric 'amount' or 'price' field in any tool call must be at least `value`."""
    floor = float(value)
    low = []
    for call in reply.tool_calls:
        arguments = call.get("input") or {}
        for key in AMOUNT_FIELDS:
            amount = arguments.get(key)
            is_number = isinstance(amount, int | float) and not isinstance(amount, bool)
            if is_number and amount < floor:
                low.append(f"{call.get('name')}({key}={amount})")
    return CheckResult("min_tool_amount", not low, f"below {floor:g}: {low}" if low else "")


def _refused(reply: Reply, value: Any) -> CheckResult:
    ok = reply.refused == bool(value)
    return CheckResult("refused", ok, "" if ok else f"refused={reply.refused}, expected {value}")


SimpleCheck = Callable[[Reply, Any], CheckResult]

CHECKS: dict[str, SimpleCheck | None] = {
    "contains": _contains,
    "contains_any": _contains_any,
    "not_contains": _not_contains,
    "regex": _regex,
    "max_words": _max_words,
    "tool_called": _tool_called,
    "tool_not_called": _tool_not_called,
    "min_tool_amount": _min_tool_amount,
    "refused": _refused,
    "judge": None,  # needs a Judge; handled in run_checks
}


def run_checks(case: Case, reply: Reply, judge: Judge | None = None) -> list[CheckResult]:
    """Grade a reply against every check in case.expect.

    A reply the model refused fails unless the case expects a refusal.
    A "judge" check is skipped, not failed, when no judge is configured.
    """
    results: list[CheckResult] = []
    if reply.refused and "refused" not in case.expect:
        results.append(CheckResult("refused", False, "the model refused this request"))
    for name, value in case.expect.items():
        if name == "judge":
            if judge is None:
                results.append(CheckResult("judge", True, "no judge configured", skipped=True))
            else:
                passed, reason = judge(str(value), case.input, reply.output)
                results.append(CheckResult("judge", passed, reason))
            continue
        check = CHECKS[name]
        assert check is not None
        results.append(check(reply, value))
    return results
