"""An MCP server that gives AI coding agents the team's standards and checks.

Run it with `aikit mcp`, or let Claude Code start it from the repository's .mcp.json.
Needs the MCP Python SDK 2.x: `pip install "aikit[mcp]"`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError

from aikit.standards import checks

INSTRUCTIONS = (
    "The team's engineering standards. Before you change code, read the standards that apply "
    "(list_standards, then get_standard). Before you commit, run check_commit_message, and run "
    "scan_diff_for_secrets and check_pr_size on the staged diff."
)


def build_server(standards_dir: Path) -> MCPServer:
    server = MCPServer("engineering-standards", instructions=INSTRUCTIONS)

    @server.tool()
    def list_standards() -> list[dict[str, str]]:
        """List the team's standards with a one-line summary of each."""
        return checks.list_standards(standards_dir)

    @server.tool()
    def get_standard(name: str) -> str:
        """Return the full text of one standard, by the name list_standards gives."""
        try:
            return checks.read_standard(standards_dir, name)
        except ValueError as error:  # the agent sees this message and can correct the name
            raise ToolError(str(error)) from error

    @server.tool()
    def search_standards(query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Find lines in the standards that contain every word of the query."""
        return checks.search_standards(standards_dir, query, limit)

    @server.tool()
    def check_commit_message(message: str) -> dict[str, Any]:
        """Check a commit message against the git standard. Returns ok and a list of problems."""
        return checks.check_commit_message(message)

    @server.tool()
    def scan_diff_for_secrets(diff: str) -> list[dict[str, Any]]:
        """Look for keys, tokens, passwords and .env files in the added lines of a unified diff."""
        return checks.scan_diff_for_secrets(diff)

    @server.tool()
    def check_pr_size(diff: str, max_lines: int = 400) -> dict[str, Any]:
        """Say whether a diff is small enough to review well, and how to split it if not."""
        return checks.check_pr_size(diff, max_lines)

    @server.resource("standards://{name}", mime_type="text/markdown")
    def standard(name: str) -> str:
        """One standard as a Markdown document."""
        try:
            return checks.read_standard(standards_dir, name)
        except ValueError as error:
            raise ResourceError(str(error)) from error

    return server


def main(standards_dir: Path | None = None) -> None:
    folder = standards_dir or checks.default_standards_dir()
    if not folder.is_dir():
        raise FileNotFoundError(f"standards folder not found: {folder}")
    build_server(folder).run()


if __name__ == "__main__":
    main()
