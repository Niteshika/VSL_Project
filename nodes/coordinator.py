import json
import os
from pathlib import Path

from groq import Groq

from state import VSLState
from memory_manager import load_memory, extract_memory_update, propose_update

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "coordinator.txt"
_MODEL = "llama-3.3-70b-versatile"


def coordinator_node(state: VSLState) -> dict:
    print("[Coordinator] Analyzing product and assigning pipeline briefs...")

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    memory = load_memory("coordinator")

    user_message = (
        f"Product Description:\n\n{state['product_description']}\n\n"
        f"[COORDINATOR MEMORY]\n{memory}"
    )

    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=2048,
        temperature=0.5,
    )

    raw_text = response.choices[0].message.content
    brief_text, memory_update = extract_memory_update(raw_text)

    try:
        json.loads(brief_text)
    except json.JSONDecodeError:
        pass

    if memory_update:
        propose_update("coordinator", memory_update, auto_approve=state.get("auto_approve_memory", False))

    print("[Coordinator] Brief assigned. Handing off to Research Agent.")
    return {"coordinator_brief": brief_text}
