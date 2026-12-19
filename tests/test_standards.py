from pathlib import Path

import pytest

from aikit.standards import checks

# Fake secrets are built from pieces so that this file never contains a real-looking key.
FAKE_AWS = "AKIA" + "Z" * 16
FAKE_GITHUB = "ghp_" + "a1" * 18
FAKE_ANTHROPIC = "sk-" + "ant-" + "b2" * 12
FAKE_OPENAI = "sk-" + "proj-" + "c3" * 12
FAKE_SLACK = "xox" + "b-" + "1234567890-abc"
FAKE_STRIPE = "sk_" + "live_" + "d4" * 10
FAKE_PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----"


@pytest.fixture
def standards_dir(tmp_path: Path) -> Path:
    (tmp_path / "git.md").write_text(
        "# Git workflow\n\n- Small pull requests\n\n## Commits\nUse imperative mood.\n",
        encoding="utf-8",
    )
    (tmp_path / "security.md").write_text(
        "# Security\nNever hardcode secrets.\nRotate secrets quarterly.\n", encoding="utf-8"
    )
    return tmp_path


def diff_adding(path: str, *lines: str, new: bool = False) -> str:
    header = [f"diff --git a/{path} b/{path}"]
    if new:
        header += ["new file mode 100644", "--- /dev/null"]
    else:
        header += [f"--- a/{path}"]
    header += [f"+++ b/{path}", f"@@ -1,1 +1,{len(lines) + 1} @@", " unchanged line"]
    return "\n".join(header + [f"+{line}" for line in lines]) + "\n"


# ---------- reading ----------


def test_list_read_and_search(standards_dir):
    listed = checks.list_standards(standards_dir)
    assert listed == [
        {"name": "git", "title": "Git workflow", "summary": "Small pull requests"},
        {"name": "security", "title": "Security", "summary": "Never hardcode secrets."},
    ]
    assert "imperative" in checks.read_standard(standards_dir, "git")
    hits = checks.search_standards(standards_dir, "rotate SECRETS")
    assert hits == [{"standard": "security", "line": 3, "text": "Rotate secrets quarterly."}]
    assert checks.search_standards(standards_dir, "   ") == []
    assert len(checks.search_standards(standards_dir, "e", limit=2)) == 2


@pytest.mark.parametrize("name", ["../secrets", "Git", "git.md", ""])
def test_read_standard_refuses_unsafe_names(standards_dir, name):
    with pytest.raises(ValueError, match="lowercase"):
        checks.read_standard(standards_dir, name)


def test_read_standard_names_the_known_ones(standards_dir):
    with pytest.raises(ValueError, match="known: git, security"):
        checks.read_standard(standards_dir, "testing")


def test_default_standards_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("AIKIT_STANDARDS_DIR", str(tmp_path))
    assert checks.default_standards_dir() == tmp_path
    monkeypatch.delenv("AIKIT_STANDARDS_DIR")
    monkeypatch.chdir(tmp_path)
    assert checks.default_standards_dir().name == "standards"
    (tmp_path / "standards").mkdir()
    assert checks.default_standards_dir() == tmp_path / "standards"


# ---------- commit messages ----------


@pytest.mark.parametrize(
    "message",
    [
        "feat: Add product search",
        "fix(cart): Stop quantity reset on refresh",
        "docs: Embed the setup video\n\nLonger explanation here.",
    ],
)
def test_good_commit_messages(message):
    assert checks.check_commit_message(message) == {"ok": True, "problems": []}


@pytest.mark.parametrize(
    ("message", "problem"),
    [
        ("Added search", "type: description"),
        ("feature: Add search", "is not one of"),
        ("feat: Added search", "imperative"),
        ("feat: Adding search", "imperative"),
        ("feat: Add search.", "period"),
        ("feat: " + "Add " * 30, "characters"),
        ("feat: Add search\nno blank line", "blank line"),
    ],
)
def test_bad_commit_messages(message, problem):
    result = checks.check_commit_message(message)
    assert not result["ok"]
    assert any(problem in p for p in result["problems"]), result["problems"]


# ---------- secrets ----------


@pytest.mark.parametrize(
    ("line", "rule"),
    [
        (f'aws = "{FAKE_AWS}"', "aws_access_key"),
        (f"token: {FAKE_GITHUB}", "github_token"),
        (f"ANTHROPIC_API_KEY={FAKE_ANTHROPIC}", "anthropic_key"),
        (f"OPENAI={FAKE_OPENAI}", "openai_key"),
        (f"slack {FAKE_SLACK}", "slack_token"),
        (f"stripe = '{FAKE_STRIPE}'", "stripe_live_key"),
        (FAKE_PRIVATE_KEY, "private_key"),
        ('db_password = "Tr0ub4dor-horse"', "secret_assignment"),  # aikit: allow-secret
        ('"api_key": "q8Fz31LmPw0x"', "secret_assignment"),  # aikit: allow-secret
    ],
)
def test_scan_finds_secrets(line, rule):
    findings = checks.scan_diff_for_secrets(diff_adding("app/config.py", "ok = 1", line))
    assert [(f["rule"], f["file"], f["line"]) for f in findings] == [(rule, "app/config.py", 3)]
    assert "…" in findings[0]["excerpt"]


@pytest.mark.parametrize(
    "line",
    [
        'password = "your-password-here"',
        'API_KEY = "${API_KEY}"',
        'token = "<paste token>"',
        f'aws = "{FAKE_AWS}"  # aikit: allow-secret',
        "password = os.environ['DB_PASSWORD']",
    ],
)
def test_scan_ignores_placeholders_and_allowed_lines(line):
    assert checks.scan_diff_for_secrets(diff_adding("app/config.py", line)) == []


def test_scan_only_reads_added_lines_and_flags_env_files():
    removed = (
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,1 @@\n"
        f'-aws = "{FAKE_AWS}"\n keep = 1\n'
    )
    assert checks.scan_diff_for_secrets(removed) == []
    env = checks.scan_diff_for_secrets(diff_adding(".env", "DEBUG=1", new=True))
    assert [f["rule"] for f in env] == ["env_file"]
    assert checks.scan_diff_for_secrets(diff_adding(".env.example", "DEBUG=1", new=True)) == []
    deleted = "diff --git a/x b/x\n--- a/x\n+++ /dev/null\n@@ -1 +0,0 @@\n-gone\n"
    assert checks.scan_diff_for_secrets(deleted) == []


# ---------- pull request size ----------


def test_pr_size():
    diff = diff_adding("a.py", "x = 1", "y = 2") + diff_adding("b.py", "z = 3")
    assert checks.diff_size(diff) == {"files": 2, "added": 3, "removed": 0, "changed": 3}
    assert checks.check_pr_size(diff, max_lines=3)["ok"]
    too_big = checks.check_pr_size(diff, max_lines=2)
    assert not too_big["ok"] and "split" in too_big["advice"]
