# VSL Studio — AI Video Sales Letter Generator

Turn a plain product description into a fully narrated marketing video (VSL — Video Sales Letter). A multi-agent LLM pipeline researches the market, profiles the audience, and writes a conversion-focused script as structured slides; a text-to-speech stage voices each slide; and a React/Remotion renderer produces the final MP4 — with on-screen visuals timed to the real narration.

> **Status:** functional end-to-end (description → script → audio → rendered video). Persistence, async job infrastructure, and in-browser video playback are on the roadmap below.

---

## What it does

```
Product description
        │
        ▼
┌──────────────────────── Multi-agent pipeline (LangGraph) ────────────────────────┐
│  Strategy Coordinator → Research → Audience & Offer → Scriptwriter                │
│  (each agent has persistent memory that carries lessons across runs)              │
└───────────────────────────────────────────────────────────────────────────────────┘
        │  validated slide JSON  (Pydantic contract)
        ▼
   Text-to-Speech  (Gemini Flash)  ── measures real audio duration per slide
        │  audio + measured durations
        ▼
   Remotion renderer (React/TypeScript)  ── frame count = duration × fps
        ▼
     vsl.mp4  (audio and visuals synced by construction)
```

## Key engineering highlights

- **Multi-agent orchestration** with [LangGraph](https://github.com/langchain-ai/langgraph): a supervisor pattern (Coordinator) feeding specialist agents (Research, Audience & Offer, Script), each with its own persistent, self-updating memory file.
- **Audio↔video synchronization done right:** slide durations are *measured* from the rendered TTS audio, not guessed by the LLM. Remotion derives each slide's frame count from that measured duration, so narration and visuals stay locked together.
- **Cross-language schema contract:** a single slide schema defined once in **Pydantic** (Python) and mirrored in **Zod** (TypeScript), so the content service and the render service can never drift out of sync.
- **Validation gate:** AI output is parsed and validated against the schema before it ever reaches the expensive TTS/render stages — malformed JSON is rejected (and retried) early.
- **Resilient TTS:** automatic back-off on API rate limits and a resumable, checkpointed enrich step that never re-pays for slides already voiced.
- **Real-time UX:** a FastAPI backend streams live per-stage progress to a Next.js frontend over Server-Sent Events.

## Tech stack

| Layer | Tools |
|------|-------|
| Agents / LLM | LangGraph, Groq (Llama 3.3 70B), Tavily (web research) |
| Backend | Python, FastAPI, Pydantic |
| Text-to-speech | Google Gemini Flash TTS |
| Rendering | Remotion (React + TypeScript), Zod |
| Frontend | Next.js (React), Server-Sent Events |

## Repository structure

```
├── graph.py              # LangGraph pipeline definition
├── state.py              # shared pipeline state
├── nodes/                # the four agents (coordinator, research, audience_offer, script)
├── prompts/              # system prompts per agent
├── tools/                # research tool (Tavily search)
├── memory_manager.py     # per-agent persistent memory (load / extract / save)
├── memory/               # agent memory files
├── video_builder.py      # JSON extraction + Pydantic validation gate
├── schema/               # slide schema: slide.py (Pydantic) + slide.ts (Zod) + sample
├── skeleton/             # TTS + enrich step (voiceover → audio + measured durations)
├── vsl-render/           # Remotion project (slide JSON → MP4)
├── vsl-frontend/         # Next.js UI (product input + live progress)
├── api.py                # FastAPI server (SSE streaming + REST)
└── main.py               # CLI entry point
```

## Getting started

### Prerequisites
- Python 3.10+
- Node.js 18+
- API keys: [Groq](https://console.groq.com), [Tavily](https://tavily.com), [Google AI Studio](https://aistudio.google.com) (Gemini)

### 1. Configure environment
```bash
cp .env.example .env
# then fill in GROQ_API_KEY, TAVILY_API_KEY, GEMINI_API_KEY
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Generate a script (product description → validated slide JSON)
```bash
python main.py "FocusFlow — an AI daily planner for freelancers that time-blocks the calendar around energy levels, deadlines, and priorities."
```
This runs the full agent pipeline and writes render-ready JSON to `vsl-render/src/video.json`.

### 4. Voice it (TTS → audio + measured durations)
```bash
python skeleton/enrich.py            # uses TTS_PROVIDER from .env (gemini | mock)
```
> No API key handy? Set `TTS_PROVIDER=mock` to generate a correctly-timed silent video and verify the whole chain offline.

### 5. Render the video
```bash
cd vsl-render
npm install
npm run studio     # live preview in the browser
npm run render     # writes out/vsl.mp4
```

### Optional: run the web UI
```bash
# terminal 1 — backend
uvicorn api:fastapi_app --port 8000 --reload
# terminal 2 — frontend
cd vsl-frontend && npm install && npm run dev
```

## Design: why duration is measured, not guessed

The riskiest integration in a system like this is keeping audio and video in sync. Instead of asking the LLM to estimate how long a slide should stay on screen, each slide's `voiceover` is sent to TTS, the resulting audio's real length is measured, and that number is written back into the slide (`duration_seconds`). The Remotion composition then sets `frames = round(duration_seconds × fps)`. Sync is therefore correct by construction rather than by tuning. See [`schema/README.md`](schema/README.md) and [`skeleton/README.md`](skeleton/README.md).

## Roadmap

- [x] **Phase 0** — Freeze the slide schema (Pydantic + Zod contract).
- [x] **Phase 1** — Walking skeleton: slide JSON → TTS → Remotion → MP4.
- [x] **Phase 2** — Content pipeline: product description → validated slide JSON via multi-agent system.
- [ ] **Phase 3** — Persistence (PostgreSQL) + async job queue + object storage; idempotent, checkpointed stages.
- [ ] **Phase 4** — Full UI: session management, live progress, in-browser video playback.
- [ ] **Phase 5** — Scale & harden: distributed rendering, retry/backoff policies, human-in-the-loop approval, tracing and cost controls.

## Notes

This project was built as an exercise in risk-first, incremental system design: prove the hard end-to-end integration (audio↔video sync) before layering on infrastructure. Each phase produces a working artifact rather than a half-built layer.
