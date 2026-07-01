import json
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from graph import app

_RENDER_JSON = Path(__file__).parent / "vsl-render" / "src" / "video.json"


def run(product_description: str) -> dict:
    print("\n=== VSL Generator ===\n")
    print("Pipeline: Coordinator → Research → Audience & Offer → Script\n")

    initial_state = {
        "product_description": product_description,
        "coordinator_brief": "",
        "market_report": "",
        "persuasion_brief": "",
        "vsl_script": "",
        "vsl_video": {},
    }

    result = app.invoke(initial_state)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outputs_dir = Path(__file__).parent / "outputs"
    outputs_dir.mkdir(exist_ok=True)

    video = result.get("vsl_video") or {}

    # Archive this run's Video JSON for inspection.
    archive_path = outputs_dir / f"vsl_video_{timestamp}.json"
    archive_path.write_text(json.dumps(video, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save full pipeline output (all agent stages) for debugging.
    full_output_path = outputs_dir / f"vsl_full_{timestamp}.json"
    full_output = {
        "product_description": result["product_description"],
        "coordinator_brief": _try_parse_json(result["coordinator_brief"]),
        "market_report": _try_parse_json(result["market_report"]),
        "persuasion_brief": _try_parse_json(result["persuasion_brief"]),
        "vsl_video": video,
    }
    full_output_path.write_text(
        json.dumps(full_output, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Drop the render-ready JSON straight into the Remotion project.
    # duration_seconds is null here — the TTS/enrich stage measures it.
    _RENDER_JSON.parent.mkdir(parents=True, exist_ok=True)
    _RENDER_JSON.write_text(json.dumps(video, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== Complete ===")
    print(f"Video JSON archived:   {archive_path}")
    print(f"Full pipeline output:  {full_output_path}")
    print(f"Render input written:  {_RENDER_JSON}")
    print("\nNext:")
    print("  1) python skeleton/enrich.py      # TTS → measured durations + audio")
    print("  2) cd vsl-render && npm run render # → out/vsl.mp4")

    return result


def _try_parse_json(text: str):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


if __name__ == "__main__":
    if len(sys.argv) > 1:
        description = " ".join(sys.argv[1:])
    else:
        print("Enter your product description (press Enter twice when done):")
        lines = []
        while True:
            line = input()
            if line == "" and lines and lines[-1] == "":
                break
            lines.append(line)
        description = "\n".join(lines).strip()

    if not description:
        print("Error: product description cannot be empty.")
        sys.exit(1)

    run(description)
