import json
from pathlib import Path

import anthropic

from state import VSLState

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "research.txt"


def research_node(state: VSLState) -> dict:
    print("[Research] Analyzing product and market...")

    client = anthropic.Anthropic()
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    user_message = f"Product Description:\n\n{state['product_description']}"

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        message = stream.get_final_message()

    research_text = next(
        block.text for block in message.content if block.type == "text"
    )

    try:
        json.loads(research_text)
    except json.JSONDecodeError:
        pass

    print("[Research] Done.")
    return {"research": research_text}
