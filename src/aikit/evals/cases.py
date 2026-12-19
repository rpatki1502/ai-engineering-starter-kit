"""Eval cases: one JSON object per line in a .jsonl file."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aikit.evals.checks import CHECKS


@dataclass(frozen=True)
class Case:
    id: str
    input: str
    expect: dict[str, Any]
    context: dict[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()


def _parse_case(data: Any, where: str) -> Case:
    if not isinstance(data, dict):
        raise ValueError(f"{where}: each line must be a JSON object")
    case_id = data.get("id")
    text = data.get("input")
    expect = data.get("expect")
    if not isinstance(case_id, str) or not case_id:
        raise ValueError(f"{where}: 'id' must be a non-empty string")
    if not isinstance(text, str):
        raise ValueError(f"{where}: 'input' must be a string")
    if not isinstance(expect, dict) or not expect:
        raise ValueError(f"{where}: 'expect' must name at least one check")
    unknown = sorted(set(expect) - set(CHECKS))
    if unknown:
        known = ", ".join(sorted(CHECKS))
        raise ValueError(f"{where}: unknown check {', '.join(unknown)} (known: {known})")
    context = data.get("context", {})
    if not isinstance(context, dict):
        raise ValueError(f"{where}: 'context' must be an object")
    tags = data.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        raise ValueError(f"{where}: 'tags' must be a list of strings")
    return Case(id=case_id, input=text, expect=expect, context=context, tags=tuple(tags))


def load_cases(path: str | Path) -> list[Case]:
    """Read cases from a .jsonl file. Blank lines and lines starting with # are skipped."""
    cases: list[Case] = []
    seen: set[str] = set()
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    for line_number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        where = f"{path}:{line_number}"
        try:
            data = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{where}: not valid JSON ({error.msg})") from error
        case = _parse_case(data, where)
        if case.id in seen:
            raise ValueError(f"{where}: duplicate case id '{case.id}'")
        seen.add(case.id)
        cases.append(case)
    if not cases:
        raise ValueError(f"{path}: no cases found")
    return cases
