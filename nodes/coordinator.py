import json
from pathlib import Path

import anthropic

from state import VSLState

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "coordinator.txt"


def coordinator_node(state: VSLState) -> dict:
    print("[Coordinator] Analyzing product and assigning pipeline briefs...")

    client = anthropic.Anthropic()
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    user_message = f"Product Description:\n\n{state['product_description']}"

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        message = stream.get_final_message()

    brief_text = next(
        block.text for block in message.content if block.type == "text"
    )

    try:
        json.loads(brief_text)
    except json.JSONDecodeError:
        pass

    print("[Coordinator] Brief assigned. Handing off to Research Agent.")
    return {"coordinator_brief": brief_text}
