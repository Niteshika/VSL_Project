import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import type { Video } from "./schema";
import { SlideView } from "./Slide";

/**
 * Lays out slides back-to-back. Each slide occupies exactly
 * round(duration_seconds * fps) frames, and its TTS audio plays underneath —
 * so audio and visuals are locked together by construction.
 */
export const VslVideo: React.FC<{ video: Video }> = ({ video }) => {
  const { fps, slides } = video;
  let from = 0;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {slides.map((slide) => {
        const durationInFrames = Math.round((slide.duration_seconds as number) * fps);
        const seq = (
          <Sequence key={slide.id} from={from} durationInFrames={durationInFrames}>
            <SlideView slide={slide} />
            {slide.audio_path ? <Audio src={staticFile(slide.audio_path)} /> : null}
          </Sequence>
        );
        from += durationInFrames;
        return seq;
      })}
    </AbsoluteFill>
  );
};
