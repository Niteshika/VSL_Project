from pathlib import Path

import anthropic

from state import VSLState

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "script.txt"


def script_node(state: VSLState) -> dict:
    print("[Script] Writing conversion-focused VSL script...")

    client = anthropic.Anthropic()
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    user_message = (
        f"Product Description:\n\n{state['product_description']}\n\n"
        f"Coordinator Brief:\n\n{state['coordinator_brief']}\n\n"
        f"Market Research Report:\n\n{state['market_report']}\n\n"
        f"Persuasion Brief:\n\n{state['persuasion_brief']}"
    )

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=16000,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        message = stream.get_final_message()

    script_text = next(
        block.text for block in message.content if block.type == "text"
    )

    print("[Script] VSL script complete.")
    return {"vsl_script": script_text}
