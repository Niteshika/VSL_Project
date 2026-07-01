import json
import os
from pathlib import Path

from groq import Groq

from state import VSLState
from memory_manager import load_memory, extract_memory_update, propose_update
from tools import run_research_searches

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "research.txt"
_MODEL = "llama-3.3-70b-versatile"


def research_node(state: VSLState) -> dict:
    print("[Research] Running web searches...")
    search_results = run_research_searches(
        state["product_description"],
        state["coordinator_brief"],
    )

    print("[Research] Synthesizing market report...")
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    memory = load_memory("research")

    user_message = (
        f"Product Description:\n\n{state['product_description']}\n\n"
        f"Coordinator Brief:\n\n{state['coordinator_brief']}\n\n"
        f"[WEB SEARCH RESULTS]\n{search_results}\n\n"
        f"[RESEARCH MEMORY]\n{memory}"
    )

    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=4096,
        temperature=0.5,
    )

    raw_text = response.choices[0].message.content
    report_text, memory_update = extract_memory_update(raw_text)

    try:
        json.loads(report_text)
    except json.JSONDecodeError:
        pass

    if memory_update:
        propose_update("research", memory_update, auto_approve=state.get("auto_approve_memory", False))

    print("[Research] Market report complete. Handing off to Audience & Offer Agent.")
    return {"market_report": report_text}
