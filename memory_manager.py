"""
Memory Manager — handles per-agent persistent memory files.
"""

import os
import re
import sys
from pathlib import Path

_MEMORY_DIR = Path(__file__).parent / "memory"
_AGENTS = ["coordinator", "research", "audience_offer", "script"]


def load_memory(agent: str) -> str:
    path = _MEMORY_DIR / f"{agent}.md"
    if not path.exists():
        return "No memory yet — this is the first run."
    content = path.read_text(encoding="utf-8").strip()
    lines = [
        line for line in content.splitlines()
        if line.strip()
        and not line.strip().startswith("#")
        and not line.strip().startswith("<!--")
        and not line.strip().startswith("-->")
    ]
    if not lines:
        return "No memory yet — this is the first run."
    return content


def _backup(path: Path) -> None:
    if path.exists():
        path.with_suffix(".md.bak").write_text(
            path.read_text(encoding="utf-8"), encoding="utf-8"
        )


def _save(agent: str, path: Path, update_text: str, reason: str) -> None:
    _backup(path)
    path.write_text(update_text, encoding="utf-8")
    print(f"[Memory] Saved update for {agent} ({reason}).")


def _interactive() -> bool:
    """True only when there's a real terminal to prompt on.

    A web server / UI worker / job runner has no interactive stdin, so calling
    input() there raises EOFError or hangs the request. This lets propose_update
    fall back to auto-save instead of blocking.
    """
    try:
        return bool(sys.stdin) and sys.stdin.isatty()
    except Exception:
        return False


def propose_update(agent: str, update_text: str, auto_approve: bool = False) -> None:
    update_text = update_text.strip()
    if not update_text:
        return
    path = _MEMORY_DIR / f"{agent}.md"

    # Env override for servers that don't set the flag per-request.
    force_auto = os.environ.get("MEMORY_AUTO_APPROVE", "").lower() in ("1", "true", "yes")

    # Never block on input() outside an interactive terminal — this is the
    # safeguard that keeps the pipeline from hanging under the UI/API.
    if auto_approve or force_auto:
        _save(agent, path, update_text, "auto-approve")
        return
    if not _interactive():
        _save(agent, path, update_text, "non-interactive")
        return

    print(f"\n{'─' * 60}")
    print(f"[Memory] {agent.upper()} agent proposes the following memory update:\n")
    print(update_text)
    print(f"{'─' * 60}")
    while True:
        choice = input(f"Save this to memory/{agent}.md? [y/n]: ").strip().lower()
        if choice in ("y", "n"):
            break
        print("Please enter 'y' or 'n'.")
    if choice == "y":
        _save(agent, path, update_text, "approved")
    else:
        print(f"[Memory] Update discarded for {agent}.\n")


_MEM_OPEN = re.compile(
    r"(?:<MEMORY_UPDATE>|-{0,3}\s*MEMORY[ _]UPDATE\s*-{0,3})",
    re.IGNORECASE,
)
_MEM_CLOSE = re.compile(r"</MEMORY_UPDATE>", re.IGNORECASE)


def extract_memory_update(response_text: str) -> tuple[str, str]:
    open_match = _MEM_OPEN.search(response_text)
    if not open_match:
        return response_text.strip(), ""
    clean_output = response_text[: open_match.start()].strip()
    memory_region = response_text[open_match.end():]
    close_match = _MEM_CLOSE.search(memory_region)
    if close_match:
        memory_region = memory_region[: close_match.start()]
    memory_update = memory_region.strip().rstrip("-").strip()
    return clean_output, memory_update
