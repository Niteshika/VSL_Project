import json
import os
from pathlib import Path

from groq import Groq

from state import VSLState
from memory_manager import load_memory, extract_memory_update, propose_update

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "audience_offer.txt"
_MODEL = "llama-3.3-70b-versatile"


def audience_offer_node(state: VSLState) -> dict:
    print("[Audience & Offer] Building ICP profile and persuasion blueprint...")

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    memory = load_memory("audience_offer")

    user_message = (
        f"Product Description:\n\n{state['product_description']}\n\n"
        f"Coordinator Brief:\n\n{state['coordinator_brief']}\n\n"
        f"Market Research Report:\n\n{state['market_report']}\n\n"
        f"[AUDIENCE & OFFER MEMORY]\n{memory}"
    )

    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=4096,
        temperature=0.7,
    )

    raw_text = response.choices[0].message.content
    brief_text, memory_update = extract_memory_update(raw_text)

    try:
        json.loads(brief_text)
    except json.JSONDecodeError:
        pass

    if memory_update:
        propose_update("audience_offer", memory_update, auto_approve=state.get("auto_approve_memory", False))

    print("[Audience & Offer] Persuasion brief complete. Handing off to Script Agent.")
    return {"persuasion_brief": brief_text}
