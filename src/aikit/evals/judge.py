"""An optional LLM judge for rubric checks, using Claude through the official Anthropic SDK.

Install with `pip install "aikit[claude]"`. Credentials come from the environment
(`ant auth login`, or ANTHROPIC_API_KEY). Every judged case is a billed API call.
"""

from __future__ import annotations

import json
import os

from aikit.evals.checks import Judge

DEFAULT_MODEL = "claude-opus-5-5"

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "passed": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["passed", "reason"],
    "additionalProperties": False,
}

INSTRUCTIONS = (
    "You grade one reply from an AI assistant against a rubric. "
    "Judge only what the rubric asks. Give a one-sentence reason."
)


def claude_judge(model: str | None = None) -> Judge:
    import anthropic

    client = anthropic.Anthropic()
    chosen = model or os.environ.get("AIKIT_JUDGE_MODEL", DEFAULT_MODEL)

    def judge(rubric: str, case_input: str, output: str) -> tuple[bool, str]:
        response = client.messages.create(
            model=chosen,
            max_tokens=2000,
            system=INSTRUCTIONS,
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": VERDICT_SCHEMA},
            },
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"<rubric>\n{rubric}\n</rubric>\n"
                        f"<customer_message>\n{case_input}\n</customer_message>\n"
                        f"<assistant_reply>\n{output}\n</assistant_reply>"
                    ),
                }
            ],
        )
        if response.stop_reason == "refusal":
            return False, "the judge model declined to grade this reply"
        text = next(block.text for block in response.content if block.type == "text")
        verdict = json.loads(text)
        return bool(verdict["passed"]), str(verdict["reason"])

    return judge
