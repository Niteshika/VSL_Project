import json
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from graph import app


def run(product_description: str) -> dict:
    print("\n=== VSL Script Generator ===\n")
    print("Pipeline: Coordinator → Research → Audience & Offer → Script\n")

    initial_state = {
        "product_description": product_description,
        "coordinator_brief": "",
        "market_report": "",
        "persuasion_brief": "",
        "vsl_script": "",
    }

    result = app.invoke(initial_state)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outputs_dir = Path(__file__).parent / "outputs"
    outputs_dir.mkdir(exist_ok=True)

    # Save the final VSL script as plain text
    script_path = outputs_dir / f"vsl_script_{timestamp}.txt"
    script_path.write_text(result["vsl_script"], encoding="utf-8")

    # Save full pipeline output as JSON for inspection
    full_output_path = outputs_dir / f"vsl_full_{timestamp}.json"
    full_output = {
        "product_description": result["product_description"],
        "coordinator_brief": _try_parse_json(result["coordinator_brief"]),
        "market_report": _try_parse_json(result["market_report"]),
        "persuasion_brief": _try_parse_json(result["persuasion_brief"]),
        "vsl_script": result["vsl_script"],
    }
    full_output_path.write_text(
        json.dumps(full_output, indent=2), encoding="utf-8"
    )

    print(f"\n=== Complete ===")
    print(f"VSL script saved to:      {script_path}")
    print(f"Full pipeline output:     {full_output_path}")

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
