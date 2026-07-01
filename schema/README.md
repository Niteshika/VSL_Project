# VSL Slide Schema (Phase 0)

The single contract between the **content side** (Python agents) and the
**render side** (Remotion / TypeScript). Everything downstream is a function of
this shape, so it is defined once here and mirrored in two languages.

## Files

- `slide.py` — Pydantic models (`Slide`, `Video`). Source of truth for the agents.
- `slide.ts` — Zod mirror. Source of truth for the Remotion composition.
- `examples/sample_video.json` — a hand-written, valid video used to test both.

## The contract

A `Video` is global render settings (`fps`, `width`, `height`) plus an ordered
list of `Slide`s. Each `Slide` carries the `voiceover` text (what TTS speaks)
and the visuals shown while it plays.

### `duration_seconds` is measured, not guessed

This is the whole point of the schema. `duration_seconds` is **nullable**:

- The script agent emits slides with `duration_seconds: null`.
- The TTS stage renders the `voiceover` to audio, measures its real length, and
  writes that number back.
- Remotion then sets each slide's frame count to
  `round(duration_seconds * fps)`.

That flow keeps audio and video in sync by construction — the video length is
derived from the audio, never assumed. `slide.ts` throws if you try to compute
frames for a slide that hasn't been measured yet.

## Validation rules

- `voiceover` and `headline` must be non-blank.
- `slides` must be non-empty; `index` values must be `0..N` sequential; `id`s unique.
- `fps` in `(0, 120]`; `duration_seconds`, when present, `> 0`.

## Check the sample against both schemas

```bash
# Python (Pydantic)
python schema/slide.py

# TypeScript (Zod) — needs `npm i zod` and a TS runner such as tsx
npx tsx schema/validate_sample.ts   # add in Phase 1, or inline the parse
```

> **v1 draft.** Phase 1 (the walking skeleton) will validate these assumptions.
> The likely change is nothing structural — just confirming that measured
> durations replace the placeholders in `sample_video.json`. Keep `slide.py`
> and `slide.ts` in sync whenever a field changes.
