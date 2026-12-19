"""Read the team's standards and check changes against them. Pure functions, no network."""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def default_standards_dir() -> Path:
    """AIKIT_STANDARDS_DIR, else ./standards, else the standards folder of this repository."""
    configured = os.environ.get("AIKIT_STANDARDS_DIR")
    if configured:
        return Path(configured)
    local = Path.cwd() / "standards"
    if local.is_dir():
        return local
    return Path(__file__).resolve().parents[3] / "standards"


# ---------- reading standards ----------


def _summary(text: str) -> tuple[str, str]:
    title, summary = "", ""
    for line in text.splitlines():
        stripped = line.strip()
        if not title and stripped.startswith("# "):
            title = stripped[2:].strip()
        elif title and stripped and not stripped.startswith("#"):
            summary = stripped.lstrip("-* ").strip()
            break
    return title, summary


def list_standards(directory: Path) -> list[dict[str, str]]:
    items = []
    for path in sorted(directory.glob("*.md")):
        title, summary = _summary(path.read_text(encoding="utf-8"))
        items.append({"name": path.stem, "title": title or path.stem, "summary": summary})
    return items


def read_standard(directory: Path, name: str) -> str:
    if not NAME_PATTERN.match(name):
        raise ValueError("a standard name uses only lowercase letters, digits and hyphens")
    path = directory / f"{name}.md"
    if not path.is_file():
        known = ", ".join(item["name"] for item in list_standards(directory))
        raise ValueError(f"no standard named {name!r}; known: {known}")
    return path.read_text(encoding="utf-8")


def search_standards(directory: Path, query: str, limit: int = 20) -> list[dict[str, Any]]:
    words = [word.lower() for word in query.split() if word.strip()]
    if not words:
        return []
    hits: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            lowered = line.lower()
            if all(word in lowered for word in words):
                hits.append({"standard": path.stem, "line": number, "text": line.strip()})
                if len(hits) >= limit:
                    return hits
    return hits


# ---------- commit messages (see standards/git.md) ----------

COMMIT_TYPES = ("feat", "fix", "chore", "docs", "refactor", "test", "style", "perf", "ci", "build")
SUBJECT = re.compile(r"^(?P<type>[a-z]+)(\([a-z0-9._/-]+\))?!?: (?P<description>.+)$")
NOT_IMPERATIVE_ENDINGS = ("ed", "ing")
IMPERATIVE_EXCEPTIONS = {"embed", "feed", "need", "seed", "speed", "shed", "bring", "string"}
MAX_SUBJECT = 72


def check_commit_message(message: str) -> dict[str, Any]:
    lines = message.strip("\n").splitlines()
    subject = lines[0].strip() if lines else ""
    problems: list[str] = []
    match = SUBJECT.match(subject)
    if not match:
        problems.append("subject must look like 'type: description', e.g. 'fix: Stop cart reset'")
    else:
        if match["type"] not in COMMIT_TYPES:
            problems.append(f"type '{match['type']}' is not one of {', '.join(COMMIT_TYPES)}")
        first_word = match["description"].split()[0].lower()
        if first_word.endswith(NOT_IMPERATIVE_ENDINGS) and first_word not in IMPERATIVE_EXCEPTIONS:
            problems.append(f"start with an imperative verb ('Add', not '{first_word}')")
    if len(subject) > MAX_SUBJECT:
        problems.append(f"subject is {len(subject)} characters; keep it to {MAX_SUBJECT}")
    if subject.endswith("."):
        problems.append("no period at the end of the subject")
    if len(lines) > 1 and lines[1].strip():
        problems.append("leave a blank line between the subject and the body")
    return {"ok": not problems, "problems": problems}


# ---------- diffs ----------


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    rule: str
    excerpt: str


SECRET_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai_key", re.compile(r"\bsk-(?!ant-)(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("stripe_live_key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}")),
    (
        "secret_assignment",
        re.compile(
            r"(?i)(?:api[_-]?key|secret|password|passwd|token)\w*[\"']?\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']"
        ),
    ),
]
PLACEHOLDER_HINTS = ("example", "your", "xxx", "changeme", "placeholder", "dummy", "<", "${", "***")
ENV_FILE = re.compile(r"(^|/)\.env(\.[A-Za-z0-9_-]+)?$")
ENV_TEMPLATES = (".example", ".sample", ".template")
ALLOW_PRAGMA = "aikit: allow-secret"
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(?P<start>\d+)(?:,\d+)? @@")


def _mask(secret: str) -> str:
    return secret[:4] + "…" if len(secret) > 4 else "…"


def _added_lines(diff: str):
    """Yield (file, new line number, text) for every added line of a unified diff."""
    current_file, line_number = "", 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            current_file = "" if path == "/dev/null" else path.removeprefix("b/")
            continue
        hunk = HUNK.match(raw)
        if hunk:
            line_number = int(hunk["start"])
            continue
        if raw.startswith("+") and current_file:
            yield current_file, line_number, raw[1:]
            line_number += 1
        elif raw.startswith(" "):
            line_number += 1


def _new_files(diff: str) -> list[str]:
    files, pending_new = [], False
    for raw in diff.splitlines():
        if raw.startswith("diff --git"):
            pending_new = False
        elif raw.startswith("new file mode") or raw.startswith("--- /dev/null"):
            pending_new = True
        elif raw.startswith("+++ ") and pending_new:
            files.append(raw[4:].strip().removeprefix("b/"))
    return files


def scan_diff_for_secrets(diff: str) -> list[dict[str, Any]]:
    findings: list[Finding] = []
    for path in _new_files(diff):
        if ENV_FILE.search(path) and not path.endswith(ENV_TEMPLATES):
            findings.append(Finding(path, 0, "env_file", "a .env file is being committed"))
    for path, line_number, text in _added_lines(diff):
        if ALLOW_PRAGMA in text:
            continue
        for rule, pattern in SECRET_RULES:
            match = pattern.search(text)
            if not match:
                continue
            secret = match.group(match.lastindex or 0)
            if rule == "secret_assignment" and any(h in secret.lower() for h in PLACEHOLDER_HINTS):
                continue
            findings.append(Finding(path, line_number, rule, _mask(secret)))
            break
    return [asdict(finding) for finding in findings]


def diff_size(diff: str) -> dict[str, int]:
    files = added = removed = 0
    for raw in diff.splitlines():
        if raw.startswith("diff --git"):
            files += 1
        elif raw.startswith("+") and not raw.startswith("+++"):
            added += 1
        elif raw.startswith("-") and not raw.startswith("---"):
            removed += 1
    return {"files": files, "added": added, "removed": removed, "changed": added + removed}


def check_pr_size(diff: str, max_lines: int = 400) -> dict[str, Any]:
    size = diff_size(diff)
    ok = size["changed"] <= max_lines
    advice = ""
    if not ok:
        advice = f"{size['changed']} lines changed; split it into parts under {max_lines} each"
    return {"ok": ok, **size, "advice": advice}
