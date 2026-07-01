import json
import os
from pathlib import Path

from groq import Groq
from pydantic import ValidationError

from state import VSLState
from memory_manager import load_memory, extract_memory_update, propose_update
from video_builder import extract_json_object, build_video

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "script.txt"
_MODEL = "llama-3.3-70b-versatile"
_MAX_ATTEMPTS = 2


def script_node(state: VSLState) -> dict:
    print("[Script] Writing conversion-focused VSL slide JSON...")

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    memory = load_memory("script")

    base_user = (
        f"Product Description:\n\n{state['product_description']}\n\n"
        f"Coordinator Brief:\n\n{state['coordinator_brief']}\n\n"
        f"Market Research Report:\n\n{state['market_report']}\n\n"
        f"Persuasion Brief:\n\n{state['persuasion_brief']}\n\n"
        f"[SCRIPT MEMORY]\n{memory}"
    )

    last_error = None
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        user_message = base_user
        if last_error:
            user_message += (
                f"\n\n[YOUR PREVIOUS OUTPUT WAS REJECTED]\n"
                f"It failed validation with: {last_error}\n"
                f"Return the corrected JSON object (and memory block). "
                f"Every slide needs id, index (0-based sequential), non-empty voiceover and headline."
            )

        response = client.chat.completions.create(
            model=_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            max_tokens=8192,
            temperature=0.8,
        )

        raw_text = response.choices[0].message.content

        # Strip the memory block FIRST so it can never break JSON parsing.
        clean_output, memory_update = extract_memory_update(raw_text)

        # Validation gate: parse + validate before anything downstream runs.
        try:
            payload = extract_json_object(clean_output)
            video = build_video(payload, state["product_description"])
        except (ValueError, ValidationError, json.JSONDecodeError) as err:
            last_error = str(err)
            print(f"[Script] Attempt {attempt}/{_MAX_ATTEMPTS} rejected: {last_error}")
            continue

        # Success — save memory and hand off a validated Video.
        if memory_update:
            propose_update(
                "script", memory_update,
                auto_approve=state.get("auto_approve_memory", False),
            )
        else:
            print("[Script] Warning: no memory block found in output; skipping memory update.")

        video_dict = video.model_dump()
        print(f"[Script] Valid VSL: '{video.title}' with {len(video.slides)} slides.")
        return {
            "vsl_video": video_dict,
            "vsl_script": json.dumps(video_dict, indent=2, ensure_ascii=False),
        }

    raise RuntimeError(
        f"Script agent could not produce valid slide JSON after {_MAX_ATTEMPTS} attempts. "
        f"Last error: {last_error}"
    )
