"""
Turn a script agent's raw JSON text into a validated Video.

Two pure, testable steps:
  extract_json_object() — pull the JSON object out of an LLM response, tolerating
                          code fences and trailing junk (string-aware brace scan).
  build_video()         — assemble the full Video and validate it against the
                          Pydantic contract. This is the Phase 2 validation gate:
                          bad slides raise here, before anything reaches TTS.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

from schema import Video

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_json_object(text: str) -> dict:
    """Return the first JSON object in `text` as a dict.

    Handles: raw JSON, ```json fenced JSON, and JSON followed by trailing text.
    The brace scan is string-aware so a "{" inside a voiceover doesn't fool it.
    """
    text = (text or "").strip()

    fence = _FENCE.search(text)
    if fence:
        text = fence.group(1).strip()

    # Fast path: the whole thing is already valid JSON.
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    if start == -1:
        raise ValueError("no JSON object found in model output")

    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        c = text[i]
        if in_string:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == '"':
                in_string = False
            continue
        if c == '"':
            in_string = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])

    raise ValueError("unbalanced braces — could not isolate a JSON object")


def build_video(payload: dict, product_description: str, video_id: str | None = None) -> Video:
    """Assemble and validate a Video from the agent payload {title, slides:[...]}.

    Raises pydantic.ValidationError / ValueError if the slides don't satisfy the
    contract (missing fields, non-sequential indices, duplicate ids, etc.).
    """
    slides = payload.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ValueError("payload missing a non-empty 'slides' array")

    title = (payload.get("title") or "Untitled VSL").strip() or "Untitled VSL"
    video_dict = {
        "id": video_id or f"vsl-{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "title": title,
        "source_product_description": product_description,
        "slides": slides,
    }
    return Video.model_validate(video_dict)
