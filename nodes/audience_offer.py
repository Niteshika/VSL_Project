import json
from pathlib import Path

import anthropic

from state import VSLState

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "audience_offer.txt"


def audience_offer_node(state: VSLState) -> dict:
    print("[Audience & Offer] Building ICP profile and persuasion blueprint...")

    client = anthropic.Anthropic()
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    user_message = (
        f"Product Description:\n\n{state['product_description']}\n\n"
        f"Coordinator Brief:\n\n{state['coordinator_brief']}\n\n"
        f"Market Research Report:\n\n{state['market_report']}"
    )

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=4096,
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

    print("[Audience & Offer] Persuasion brief complete. Handing off to Script Agent.")
    return {"persuasion_brief": brief_text}
