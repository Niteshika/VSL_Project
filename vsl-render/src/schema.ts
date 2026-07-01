/**
 * Render-side copy of the slide schema (zod v4).
 *
 * This is a deliberate, self-contained mirror of ../../schema/slide.ts so the
 * Remotion bundler never imports across project boundaries. Keep it in sync with
 * schema/slide.py (the Python source of truth) — field names must match exactly.
 */

import { z } from "zod";

export const SlideSchema = z.object({
  id: z.string().min(1),
  index: z.number().int().min(0),

  // --- Narration (drives audio, and therefore timing) ---
  voiceover: z.string().min(1),

  // --- Visuals ---
  headline: z.string().min(1),
  subhead: z.string().nullable().default(null),
  bullets: z.array(z.string()).default([]),
  background: z.string().default("#0B0B0F"),
  transition: z.string().default("fade"),

  // --- Timing: MEASURED, not guessed (null until the TTS stage runs) ---
  duration_seconds: z.number().positive().nullable().default(null),
  audio_path: z.string().nullable().default(null),
});

export type Slide = z.infer<typeof SlideSchema>;

export const VideoSchema = z
  .object({
    id: z.string().min(1),
    title: z.string().min(1),
    source_product_description: z.string(),

    fps: z.number().int().positive().max(120).default(30),
    width: z.number().int().positive().default(1920),
    height: z.number().int().positive().default(1080),

    slides: z.array(SlideSchema).min(1),
  })
  .superRefine((video, ctx) => {
    video.slides.forEach((s, i) => {
      if (s.index !== i) {
        ctx.addIssue({
          code: "custom",
          path: ["slides", i, "index"],
          message: `expected index ${i}, got ${s.index}`,
        });
      }
    });
    const ids = video.slides.map((s) => s.id);
    if (new Set(ids).size !== ids.length) {
      ctx.addIssue({
        code: "custom",
        path: ["slides"],
        message: `slide ids must be unique; got ${JSON.stringify(ids)}`,
      });
    }
  });

export type Video = z.infer<typeof VideoSchema>;

/** Frames a slide should occupy given the video fps. Requires a measured duration. */
export function slideFrameCount(slide: Slide, fps: number): number {
  if (slide.duration_seconds == null) {
    throw new Error(
      `slide '${slide.id}' has no measured duration_seconds — run the TTS stage first`,
    );
  }
  return Math.round(slide.duration_seconds * fps);
}
