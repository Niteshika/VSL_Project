"""
VSL slide schema — the single contract between the content side (Python agents)
and the render side (Remotion / TypeScript).

This is a v1 DRAFT. Phase 1 (the walking skeleton) is expected to teach us what's
missing here — most likely that `duration_seconds` must be MEASURED from the TTS
audio, not guessed by an LLM. That is why `duration_seconds` is optional below:
the script agent leaves it null; the TTS stage fills it in with the real number.

Keep schema/slide.ts (the Zod mirror) in sync with any change made here.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class Slide(BaseModel):
    """One slide = one voiceover line + the visuals shown while it plays."""

    id: str = Field(..., description="Stable unique id, e.g. 'hook', 'problem'.")
    index: int = Field(..., ge=0, description="0-based order of the slide in the video.")

    # --- Narration (drives audio, and therefore timing) ---
    voiceover: str = Field(
        ...,
        min_length=1,
        description="Exact text the TTS engine speaks for this slide.",
    )

    # --- Visuals ---
    headline: str = Field(..., min_length=1, description="Main on-screen line.")
    subhead: Optional[str] = Field(None, description="Optional secondary line.")
    bullets: List[str] = Field(default_factory=list, description="Optional on-screen bullets.")
    background: str = Field(
        "#0B0B0F",
        description="Hex color or asset path/URL used as the slide background.",
    )
    transition: str = Field(
        "fade",
        description="How this slide enters. Renderer decides the exact effect.",
    )

    # --- Timing: MEASURED, not guessed ---
    duration_seconds: Optional[float] = Field(
        None,
        gt=0,
        description=(
            "Real spoken length of `voiceover`, measured from the rendered TTS "
            "audio. NULL until the TTS stage runs. Remotion computes frame count "
            "as round(duration_seconds * video.fps)."
        ),
    )
    audio_path: Optional[str] = Field(
        None,
        description="Path/URL to this slide's rendered TTS audio. Null until TTS runs.",
    )

    @field_validator("voiceover", "headline")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be blank or whitespace-only")
        return v


class Video(BaseModel):
    """A full VSL = ordered list of slides + global render settings."""

    id: str = Field(..., description="Unique id for this video/job.")
    title: str = Field(..., min_length=1)
    source_product_description: str = Field(
        ...,
        description="The raw product description the video was generated from.",
    )

    fps: int = Field(30, gt=0, le=120)
    width: int = Field(1920, gt=0)
    height: int = Field(1080, gt=0)

    slides: List[Slide] = Field(..., min_length=1)

    @field_validator("slides")
    @classmethod
    def _indices_are_sequential(cls, slides: List[Slide]) -> List[Slide]:
        expected = list(range(len(slides)))
        actual = [s.index for s in slides]
        if actual != expected:
            raise ValueError(f"slide.index values must be 0..N sequential; got {actual}")
        ids = [s.id for s in slides]
        if len(set(ids)) != len(ids):
            raise ValueError(f"slide ids must be unique; got {ids}")
        return slides

    @property
    def total_duration_seconds(self) -> Optional[float]:
        """Sum of measured durations, or None if any slide is not yet measured."""
        if any(s.duration_seconds is None for s in self.slides):
            return None
        return sum(s.duration_seconds for s in self.slides)  # type: ignore[misc]


if __name__ == "__main__":
    # Quick self-check: validate the sample file against this model.
    import json
    import sys
    from pathlib import Path

    sample = Path(__file__).parent / "examples" / "sample_video.json"
    data = json.loads(sample.read_text())
    video = Video.model_validate(data)
    print(f"OK: '{video.title}' with {len(video.slides)} slides validated.")
    print(f"    total measured duration: {video.total_duration_seconds}s")
    sys.exit(0)
