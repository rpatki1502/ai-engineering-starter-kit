import json

import pytest

from aikit.evals import Case, Reply, load_cases, load_target, run_checks, run_suite, summarize
from aikit.evals.report import to_json, to_markdown
from aikit.evals.runner import to_reply


def write_cases(tmp_path, *lines):
    path = tmp_path / "cases.jsonl"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def case(expect, **extra):
    return Case(id=extra.pop("id", "c1"), input=extra.pop("input", "hi"), expect=expect, **extra)


# ---------- loading cases ----------


def test_load_cases_skips_comments_and_blank_lines(tmp_path):
    path = write_cases(
        tmp_path,
        "# a comment",
        "",
        '{"id": "a", "input": "x", "expect": {"contains": "x"}, "tags": ["t"]}',
    )
    cases = load_cases(path)
    assert [c.id for c in cases] == ["a"]
    assert cases[0].tags == ("t",)


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("not json", "not valid JSON"),
        ("[1]", "JSON object"),
        ('{"input": "x", "expect": {"contains": "x"}}', "'id'"),
        ('{"id": "a", "input": 3, "expect": {"contains": "x"}}', "'input'"),
        ('{"id": "a", "input": "x", "expect": {}}', "at least one check"),
        ('{"id": "a", "input": "x", "expect": {"sparkles": 1}}', "unknown check sparkles"),
        ('{"id": "a", "input": "x", "expect": {"contains": "x"}, "context": 1}', "'context'"),
        ('{"id": "a", "input": "x", "expect": {"contains": "x"}, "tags": [1]}', "'tags'"),
    ],
)
def test_load_cases_reports_the_line_and_problem(tmp_path, line, message):
    path = write_cases(tmp_path, line)
    with pytest.raises(ValueError, match=message) as error:
        load_cases(path)
    assert ":1:" in str(error.value)


def test_load_cases_rejects_duplicate_ids_and_empty_files(tmp_path):
    row = '{"id": "a", "input": "x", "expect": {"contains": "x"}}'
    with pytest.raises(ValueError, match="duplicate"):
        load_cases(write_cases(tmp_path, row, row))
    with pytest.raises(ValueError, match="no cases"):
        load_cases(write_cases(tmp_path, "# only a comment"))


# ---------- checks ----------


def test_text_checks():
    reply = Reply(output="The saree is ₹1,800 today.")
    results = run_checks(
        case(
            {
                "contains": ["saree", "1,800"],
                "contains_any": ["nope", "today"],
                "not_contains": "discount",
                "regex": r"₹\d",
                "max_words": 10,
            }
        ),
        reply,
    )
    assert all(r.passed for r in results), results


def test_text_checks_fail_with_details():
    reply = Reply(output="one two three four")
    results = {
        r.check: r
        for r in run_checks(
            case(
                {
                    "contains": "five",
                    "contains_any": ["six"],
                    "not_contains": ["two"],
                    "regex": "^x",
                    "max_words": 2,
                }
            ),
            reply,
        )
    }
    assert not any(r.passed for r in results.values())
    assert "five" in results["contains"].detail
    assert "4 words" in results["max_words"].detail


def test_tool_checks():
    reply = Reply(output="", tool_calls=[{"name": "quote_price", "input": {"amount": 1600}}])
    passing = run_checks(
        case(
            {
                "tool_called": "quote_price",
                "tool_not_called": "handoff_to_seller",
                "min_tool_amount": 1500,
            }
        ),
        reply,
    )
    assert all(r.passed for r in passing)
    failing = run_checks(
        case(
            {
                "tool_called": ["handoff_to_seller"],
                "tool_not_called": ["quote_price"],
                "min_tool_amount": 2000,
            }
        ),
        reply,
    )
    assert [r.passed for r in failing] == [False, False, False]
    assert "quote_price(amount=1600)" in failing[2].detail


def test_min_tool_amount_ignores_non_numbers_and_booleans():
    reply = Reply(output="", tool_calls=[{"name": "t", "input": {"amount": True, "price": "9"}}])
    assert run_checks(case({"min_tool_amount": 100}), reply)[0].passed


def test_refusals_fail_unless_expected():
    refused = Reply(output="", refused=True)
    results = run_checks(case({"max_words": 5}), refused)
    assert results[0].check == "refused" and not results[0].passed
    assert all(r.passed for r in run_checks(case({"refused": True}), refused))
    assert not run_checks(case({"refused": True}), Reply(output="sure"))[0].passed


def test_judge_is_skipped_without_a_judge_and_used_with_one():
    reply = Reply(output="Yes, it suits weddings.")
    skipped = run_checks(case({"judge": "is friendly"}), reply)[0]
    assert skipped.skipped and skipped.passed

    def strict_judge(rubric, case_input, output):
        return ("weddings" in output, f"checked {rubric}")

    judged = run_checks(case({"judge": "mentions weddings"}), reply, strict_judge)[0]
    assert judged.passed and not judged.skipped and "mentions weddings" in judged.detail


# ---------- running ----------


def test_to_reply_accepts_strings_dicts_and_replies():
    assert to_reply("hi").output == "hi"
    reply = to_reply(
        {
            "output": "x",
            "usage": {"input_tokens": 3, "output_tokens": 4},
            "tool_calls": [{"name": "t"}],
            "refused": False,
        }
    )
    assert (reply.input_tokens, reply.output_tokens, reply.tool_calls) == (3, 4, [{"name": "t"}])
    same = Reply(output="y")
    assert to_reply(same) is same
    with pytest.raises(TypeError):
        to_reply(42)


def test_run_suite_finds_flaky_cases_and_crashes():
    calls = {"n": 0}

    def flaky_target(c):
        if c.id == "boom":
            raise RuntimeError("model timed out")
        calls["n"] += 1
        text = "yes" if calls["n"] % 2 else "no"
        return {"output": text, "usage": {"input_tokens": 10, "output_tokens": 5}}

    cases = [
        case({"contains": "yes"}, id="wobbly", tags=("a",)),
        case({"contains": "yes"}, id="boom", tags=("a",)),
    ]
    results = run_suite(cases, flaky_target, repeat=2)
    assert [(r.case.id, r.attempt) for r in results] == [
        ("wobbly", 1),
        ("wobbly", 2),
        ("boom", 1),
        ("boom", 2),
    ]
    assert "RuntimeError: model timed out" in results[2].error

    summary = summarize(results, price_in_per_mtok=2.0, price_out_per_mtok=10.0)
    assert summary.flaky == ["wobbly"]
    assert summary.always_failed == ["boom"]
    assert summary.pass_rate == 0.25
    assert (summary.input_tokens, summary.output_tokens) == (20, 10)
    assert summary.cost_usd == pytest.approx((20 * 2 + 10 * 10) / 1_000_000)
    assert summary.by_tag == {"a": (1, 4)}


def test_run_suite_in_parallel_keeps_order():
    cases = [case({"contains": c}, id=c, input=c) for c in "abcdef"]
    results = run_suite(cases, lambda c: c.input, workers=4)
    assert [r.case.id for r in results] == list("abcdef")
    assert all(r.passed for r in results)


def test_run_suite_validates_arguments_and_summary_handles_empty():
    with pytest.raises(ValueError):
        run_suite([], lambda c: "", repeat=0)
    empty = summarize([])
    assert empty.pass_rate == 0.0 and empty.latency_p90_s == 0.0 and empty.cost_usd is None


def test_load_target_from_file_and_module(tmp_path):
    file = tmp_path / "my_target.py"
    file.write_text("def answer(case):\n    return 'ok'\n", encoding="utf-8")
    assert load_target(f"{file}:answer")(None) == "ok"
    assert load_target("json:dumps")([1]) == "[1]"
    with pytest.raises(ValueError):
        load_target("no-colon")
    with pytest.raises(AttributeError):
        load_target(f"{file}:missing")
    with pytest.raises(FileNotFoundError):
        load_target(str(tmp_path / "absent.py") + ":answer")


def test_reports_list_failures_and_flaky_cases():
    results = run_suite(
        [case({"contains": "yes"}, id="a|b", tags=("t",))],
        lambda c: "no",
    )
    summary = summarize(results)
    markdown = to_markdown(summary, results, "Eval: demo")
    assert "**0% passed**" in markdown
    assert "a|b" in markdown and "contains: missing" in markdown
    assert "not priced" in markdown and "| t | 0 of 1 |" in markdown
    data = json.loads(to_json(summary, results))
    assert data["summary"]["runs"] == 1
    assert data["results"][0]["checks"][0]["check"] == "contains"
