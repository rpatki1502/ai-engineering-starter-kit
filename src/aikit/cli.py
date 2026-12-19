"""Command line: aikit eval, check-commit, scan-diff, pr-size and mcp."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from aikit.evals.cases import load_cases
from aikit.evals.report import to_json, to_markdown
from aikit.evals.runner import load_target, run_suite, summarize
from aikit.standards import checks as standards


def _read_input(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def _eval(args: argparse.Namespace) -> int:
    cases = load_cases(args.cases)
    target = load_target(args.target)
    judge = None
    if args.judge == "claude":
        from aikit.evals.judge import claude_judge

        judge = claude_judge()
    results = run_suite(cases, target, repeat=args.repeat, workers=args.workers, judge=judge)
    summary = summarize(results, args.price_in, args.price_out)
    title = f"Eval: {Path(args.cases).parent.name or Path(args.cases).stem}"
    markdown = to_markdown(summary, results, title)
    print(markdown)
    if args.report_dir:
        folder = Path(args.report_dir)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "report.md").write_text(markdown, encoding="utf-8")
        (folder / "results.json").write_text(to_json(summary, results), encoding="utf-8")
    if summary.pass_rate < args.min_pass:
        print(f"FAIL: pass rate {summary.pass_rate:.0%} is below --min-pass {args.min_pass:.0%}")
        return 1
    return 0


def _check_commit(args: argparse.Namespace) -> int:
    message = args.message if args.message is not None else _read_input(args.file)
    result = standards.check_commit_message(message)
    for problem in result["problems"]:
        print(f"- {problem}")
    print("Commit message OK" if result["ok"] else "Commit message needs changes")
    return 0 if result["ok"] else 1


def _scan_diff(args: argparse.Namespace) -> int:
    findings = standards.scan_diff_for_secrets(_read_input(args.diff))
    for finding in findings:
        print(f"{finding['file']}:{finding['line']}: {finding['rule']} ({finding['excerpt']})")
    if findings:
        print(
            f"{len(findings)} possible secret(s). Remove them, or mark a false alarm with "
            f"'{standards.ALLOW_PRAGMA}' on that line."
        )
        return 1
    print("No secrets found in added lines")
    return 0


def _pr_size(args: argparse.Namespace) -> int:
    result = standards.check_pr_size(_read_input(args.diff), args.max_lines)
    print(f"{result['files']} files, +{result['added']} -{result['removed']}")
    if not result["ok"]:
        print(result["advice"])
    return 0 if result["ok"] else 1


def _mcp(args: argparse.Namespace) -> int:
    from aikit.standards.server import main as serve

    serve(args.standards_dir)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aikit", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("eval", help="run an eval set against a target")
    run.add_argument("cases", help="path to a .jsonl file of cases")
    run.add_argument("--target", required=True, help="'file.py:function' or 'module:function'")
    run.add_argument("--repeat", type=int, default=1, help="runs per case, to find flaky cases")
    run.add_argument("--workers", type=int, default=1, help="cases to run at the same time")
    run.add_argument("--min-pass", type=float, default=1.0, help="exit 1 below this pass rate")
    run.add_argument("--price-in", type=float, help="USD per million input tokens")
    run.add_argument("--price-out", type=float, help="USD per million output tokens")
    run.add_argument("--judge", choices=["claude"], help="grade 'judge' rubric checks with Claude")
    run.add_argument("--report-dir", help="write report.md and results.json here")
    run.set_defaults(handler=_eval)

    commit = sub.add_parser("check-commit", help="check a commit message against standards/git.md")
    commit.add_argument("message", nargs="?", help="the message (or use --file)")
    commit.add_argument("--file", default="-", help="read the message from a file, or - for stdin")
    commit.set_defaults(handler=_check_commit)

    scan = sub.add_parser("scan-diff", help="look for secrets in the added lines of a diff")
    scan.add_argument("diff", nargs="?", default="-", help="diff file, or - for stdin")
    scan.set_defaults(handler=_scan_diff)

    size = sub.add_parser("pr-size", help="fail when a diff is too big to review well")
    size.add_argument("diff", nargs="?", default="-", help="diff file, or - for stdin")
    size.add_argument("--max-lines", type=int, default=400)
    size.set_defaults(handler=_pr_size)

    mcp = sub.add_parser("mcp", help="serve the standards to AI agents over MCP (stdio)")
    mcp.add_argument("--standards-dir", type=Path, help="folder of standards/*.md")
    mcp.set_defaults(handler=_mcp)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (ValueError, FileNotFoundError, AttributeError, ImportError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
