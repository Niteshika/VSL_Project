"""
Enrich step: fill a video JSON with real TTS audio + MEASURED durations.

  vsl-render/src/video.json  (duration_seconds = null, from main.py)
        │  for each slide: TTS(voiceover) → WAV file + measured duration
        ▼
  vsl-render/src/video.json  (durations filled, in place)
  + vsl-render/public/audio/<id>.wav

By default it enriches the render input in place, so the pipeline chains:
    python main.py "..."      → writes vsl-render/src/video.json
    python skeleton/enrich.py → fills durations + audio
    cd vsl-render && npm run render

Usage:
    python skeleton/enrich.py                 # enrich vsl-render/src/video.json in place
    python skeleton/enrich.py path/to.json    # enrich a specific file in place
    python skeleton/enrich.py --sample        # enrich the bundled sample instead

Provider is chosen by TTS_PROVIDER (gemini | mock) in .env or the environment.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Make the repo root importable so `schema` and `skeleton` resolve.
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

# Load .env so GEMINI_API_KEY / TTS_PROVIDER are picked up without shell exports
# (important on Windows PowerShell, where `VAR=x cmd` inline syntax doesn't work).
try:
    from dotenv import load_dotenv

    load_dotenv(REPO_ROOT / ".env")
except ImportError:
    pass

from schema import Video  # noqa: E402
from skeleton.tts import get_tts  # noqa: E402

RENDER_JSON = REPO_ROOT / "vsl-render" / "src" / "video.json"
SAMPLE_JSON = REPO_ROOT / "schema" / "examples" / "sample_video.json"
AUDIO_DIR = REPO_ROOT / "vsl-render" / "public" / "audio"


def enrich(
    input_path: Path = RENDER_JSON,
    output_path: Path | None = None,
    audio_dir: Path = AUDIO_DIR,
    provider: str | None = None,
) -> Video:
    input_path = Path(input_path)
    output_path = Path(output_path) if output_path else input_path  # in place by default

    data = json.loads(input_path.read_text(encoding="utf-8"))
    tts = get_tts(provider)

    audio_dir = Path(audio_dir)
    audio_dir.mkdir(parents=True, exist_ok=True)

    print(f"TTS provider: {type(tts).__name__}")
    for slide in data["slides"]:
        filename = f"{slide['id']}.wav"
        wav_path = audio_dir / filename

        # Resumable: skip a slide already voiced (audio exists + duration set).
        # Lets a rate-limited or interrupted run continue without re-paying for
        # the slides it already completed.
        if slide.get("duration_seconds") and wav_path.exists():
            print(f"  {slide['id']:<12} {slide['duration_seconds']:>6.3f}s  → {filename} (cached, skipped)")
            continue

        result = tts.synthesize(slide["voiceover"])
        wav_path.write_bytes(result.wav_bytes)

        slide["duration_seconds"] = round(result.duration_seconds, 3)
        slide["audio_path"] = f"audio/{filename}"  # resolved by Remotion staticFile()
        print(f"  {slide['id']:<12} {slide['duration_seconds']:>6.3f}s  → {filename}")

        # Persist progress after every slide so a later failure loses nothing.
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    # Fail loudly if enrichment produced anything the contract rejects.
    video = Video.model_validate(data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Wrote {output_path}  |  total {video.total_duration_seconds:.3f}s across {len(video.slides)} slides")
    return video


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fill a video JSON with TTS audio + measured durations.")
    parser.add_argument("path", nargs="?", default=None, help="video JSON to enrich (default: vsl-render/src/video.json)")
    parser.add_argument("--sample", action="store_true", help="enrich the bundled sample_video.json instead")
    args = parser.parse_args()

    if args.sample:
        target = SAMPLE_JSON
    elif args.path:
        target = Path(args.path)
    else:
        target = RENDER_JSON

    if not target.exists():
        print(f"Error: {target} not found. Run `python main.py \"<product description>\"` first.")
        sys.exit(1)

    enrich(target)
