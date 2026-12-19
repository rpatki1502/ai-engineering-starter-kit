import io
import json
from pathlib import Path

from aikit.cli import main

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "shop-assistant"


def test_example_eval_passes_and_writes_reports(tmp_path, capsys):
    code = main(
        [
            "eval",
            str(EXAMPLE / "cases.jsonl"),
            "--target",
            f"{EXAMPLE / 'target.py'}:rule_based",
            "--repeat",
            "2",
            "--report-dir",
            str(tmp_path),
        ]
    )
    assert code == 0
    assert "**100% passed**" in capsys.readouterr().out
    assert (tmp_path / "report.md").is_file()
    results = json.loads((tmp_path / "results.json").read_text(encoding="utf-8"))
    assert results["summary"]["runs"] == 22
    assert results["summary"]["skipped_checks"] == 2


def test_eval_fails_below_min_pass(tmp_path, capsys):
    cases = tmp_path / "cases.jsonl"
    cases.write_text('{"id": "a", "input": "x", "expect": {"contains": "y"}}', encoding="utf-8")
    target = tmp_path / "t.py"
    target.write_text("def echo(case):\n    return case.input\n", encoding="utf-8")
    assert main(["eval", str(cases), "--target", f"{target}:echo"]) == 1
    assert "below --min-pass" in capsys.readouterr().out
    assert main(["eval", str(cases), "--target", f"{target}:echo", "--min-pass", "0"]) == 0


def test_eval_reports_bad_input_as_usage_error(tmp_path, capsys):
    assert main(["eval", str(tmp_path / "missing.jsonl"), "--target", "json:dumps"]) == 2
    assert "error:" in capsys.readouterr().err


def test_check_commit(capsys, monkeypatch):
    assert main(["check-commit", "feat: Add search"]) == 0
    assert main(["check-commit", "added search."]) == 1
    monkeypatch.setattr("sys.stdin", io.StringIO("fix: Stop crash\n"))
    assert main(["check-commit"]) == 0
    assert "Commit message OK" in capsys.readouterr().out


def test_scan_diff_and_pr_size(tmp_path, capsys):
    clean = tmp_path / "clean.diff"
    clean.write_text(
        "diff --git a/a b/a\n--- a/a\n+++ b/a\n@@ -0,0 +1 @@\n+x = 1\n", encoding="utf-8"
    )
    leaky = tmp_path / "leaky.diff"
    fake_key = "AKIA" + "Q" * 16
    leaky.write_text(
        f"diff --git a/a b/a\n--- a/a\n+++ b/a\n@@ -0,0 +1 @@\n+k = '{fake_key}'\n",
        encoding="utf-8",
    )
    assert main(["scan-diff", str(clean)]) == 0
    assert main(["scan-diff", str(leaky)]) == 1
    assert "aws_access_key" in capsys.readouterr().out
    assert main(["pr-size", str(clean)]) == 0
    assert main(["pr-size", str(clean), "--max-lines", "0"]) == 1
