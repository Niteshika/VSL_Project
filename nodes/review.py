import json
from pathlib import Path

import anthropic

from state import VSLState

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "review.txt"


def review_node(state: VSLState) -> dict:
    print("[Review] Reviewing and improving VSL script...")

    client = anthropic.Anthropic()
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    user_message = f"VSL Script to Review:\n\n{state['script']}"

    with client.messages.stream(
        model="claude-sonnet-4-6",
        max_tokens=16000,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        message = stream.get_final_message()

    review_text = next(
        block.text for block in message.content if block.type == "text"
    )

    try:
        review_data = json.loads(review_text)
        final_script = review_data.get("revised_script", state["script"])
        score = review_data.get("score", "N/A")
        issues = review_data.get("issues", [])
        print(f"[Review] Score: {score}/10 | Issues found: {len(issues)}")
    except json.JSONDecodeError:
        final_script = state["script"]

    print("[Review] Done.")
    return {"review": review_text, "final_script": final_script}
