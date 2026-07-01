# Phase 1 — Walking Skeleton (JSON → TTS → Remotion → MP4)

Proves the hard integration: a slide JSON becomes a watchable MP4 whose visuals
stay on screen exactly as long as their narration. Synchronous, ugly, no DB, no
UI, no agents — on purpose.

## Pipeline

```
schema/examples/sample_video.json
        │  skeleton/enrich.py  (TTS per slide → WAV + MEASURED duration)
        ▼
vsl-render/src/video.json  +  vsl-render/public/audio/*.wav
        │  npx remotion render   (frames = round(duration_seconds * fps))
        ▼
vsl-render/out/vsl.mp4
```

The key idea: **video length is derived from the measured audio, never guessed.**
Gemini returns raw 24 kHz mono 16-bit PCM, so each slide's duration is exact
arithmetic on the byte count — no probing needed.

## Run it

### 1. Enrich — generate audio + measured durations (Python)

```bash
pip install -r requirements.txt

# offline smoke test, no API key (silence sized to a words/sec estimate):
TTS_PROVIDER=mock python skeleton/enrich.py

# real Gemini Flash audio — put GEMINI_API_KEY in your .env first:
TTS_PROVIDER=gemini python skeleton/enrich.py
```

This writes `vsl-render/src/video.json` and `vsl-render/public/audio/*.wav`.

### 2. Render — JSON → MP4 (Node / Remotion, runs on your machine)

```bash
cd vsl-render
npm install
npm run studio    # optional: live preview at localhost:3000
npm run render    # writes out/vsl.mp4
```

> Rendering needs a real Chromium (Remotion downloads one on first run), so it
> runs locally, not in the assistant sandbox. `npm run studio` is the fastest way
> to eyeball audio↔video sync before committing to a full render.

## Files

| File | Role |
|------|------|
| `skeleton/tts.py` | Provider-agnostic TTS. `GeminiTTS` + `MockTTS`; returns WAV bytes and measured `duration_seconds`. |
| `skeleton/enrich.py` | Runs TTS over every slide, writes audio + durations, validates against the Pydantic `Video` model. |
| `vsl-render/src/Root.tsx` | Composition; total frames summed from measured durations. |
| `vsl-render/src/VslVideo.tsx` | Maps slides → back-to-back `Sequence`s, each with its `Audio`. |
| `vsl-render/src/Slide.tsx` | One slide's visuals (headline / subhead / bullets / background). |

## Switching TTS provider later

`get_tts()` is keyed on `TTS_PROVIDER`. Adding ElevenLabs/OpenAI is a new adapter
class returning the same `TTSResult` — nothing downstream changes.
