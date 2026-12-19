import asyncio

import pytest

pytest.importorskip("mcp")

from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

from aikit.standards.server import build_server, main  # noqa: E402


@pytest.fixture
def server(tmp_path):
    (tmp_path / "git.md").write_text("# Git\nUse small pull requests.\n", encoding="utf-8")
    return build_server(tmp_path)


def call(server, name, arguments):
    """Call a tool and return its structured result (lists and strings come wrapped in 'result')."""
    result = asyncio.run(server.call_tool(name, arguments))
    assert not result.is_error, result
    data = result.structured_content
    return data["result"] if list(data) == ["result"] else data


def test_server_offers_every_tool(server):
    names = {tool.name for tool in asyncio.run(server.list_tools())}
    assert names == {
        "list_standards",
        "get_standard",
        "search_standards",
        "check_commit_message",
        "scan_diff_for_secrets",
        "check_pr_size",
    }
    templates = asyncio.run(server.list_resource_templates())
    assert [t.uri_template for t in templates] == ["standards://{name}"]


def test_server_tools_answer(server):
    assert call(server, "list_standards", {}) == [
        {"name": "git", "title": "Git", "summary": "Use small pull requests."}
    ]
    assert "small pull requests" in call(server, "get_standard", {"name": "git"})
    hits = call(server, "search_standards", {"query": "small"})
    assert hits[0]["standard"] == "git"
    secret_diff = (
        "diff --git a/a b/a\n--- a/a\n+++ b/a\n@@ -0,0 +1 @@\n+k = 'AKIA" + "W" * 16 + "'\n"
    )
    assert (
        call(server, "scan_diff_for_secrets", {"diff": secret_diff})[0]["rule"] == "aws_access_key"
    )
    verdict = call(server, "check_commit_message", {"message": "Added stuff."})
    assert verdict["ok"] is False
    size = call(server, "check_pr_size", {"diff": "+a\n+b\n", "max_lines": 1})
    assert size["ok"] is False


def test_server_gives_the_agent_a_readable_error(server):
    with pytest.raises(ToolError, match="lowercase letters"):
        asyncio.run(server.call_tool("get_standard", {"name": "../etc"}))
    with pytest.raises(ToolError, match="known: git"):
        asyncio.run(server.call_tool("get_standard", {"name": "testing"}))


def test_server_serves_standards_as_resources(server):
    contents = asyncio.run(server.read_resource("standards://git"))
    assert "small pull requests" in str(contents)


def test_main_needs_a_standards_folder(tmp_path):
    with pytest.raises(FileNotFoundError):
        main(tmp_path / "missing")
