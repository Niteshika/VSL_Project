import json
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from graph import app


def run(product_description: str) -> dict:
    print("\n=== VSL Script Generator — Phase 2 ===\n")

    initial_state = {
        "product_description": product_description,
        "research": "",
        "strategy": "",
        "script": "",
        "review": "",
        "final_script": "",
    }

    result = app.invoke(initial_state)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outputs_dir = Path(__file__).parent / "outputs"
    outputs_dir.mkdir(exist_ok=True)

    script_path = outputs_dir / f"vsl_script_{timestamp}.txt"
    script_path.write_text(result["final_script"], encoding="utf-8")

    full_output_path = outputs_dir / f"vsl_full_{timestamp}.json"
    full_output = {
        "product_description": result["product_description"],
        "research": _try_parse_json(result["research"]),
        "strategy": _try_parse_json(result["strategy"]),
        "review": _try_parse_json(result["review"]),
        "final_script": result["final_script"],
    }
    full_output_path.write_text(
        json.dumps(full_output, indent=2), encoding="utf-8"
    )

    print(f"\n=== Complete ===")
    print(f"Final script saved to: {script_path}")
    print(f"Full pipeline output saved to: {full_output_path}")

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
