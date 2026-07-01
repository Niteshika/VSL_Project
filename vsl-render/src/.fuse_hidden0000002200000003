import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import type { Slide } from "./schema";

/**
 * One slide's visuals. Deliberately plain — this is a skeleton. The point is
 * that it stays on screen for exactly as long as its narration, which the
 * parent Sequence guarantees.
 */
export const SlideView: React.FC<{ slide: Slide }> = ({ slide }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Quick fade-in over the first ~0.4s so cuts aren't jarring.
  const opacity = interpolate(frame, [0, Math.round(fps * 0.4)], [0, 1], {
    extrapolateRight: "clamp",
  });

  const isColor = slide.background.trim().startsWith("#");

  return (
    <AbsoluteFill
      style={{
        backgroundColor: isColor ? slide.background : "#0B0B0F",
        backgroundImage: isColor ? undefined : `url(${slide.background})`,
        backgroundSize: "cover",
        backgroundPosition: "center",
        justifyContent: "center",
        alignItems: "center",
        padding: "8%",
        fontFamily: "Inter, Arial, sans-serif",
        color: "#fff",
        textAlign: "center",
      }}
    >
      <div style={{ opacity, maxWidth: "80%" }}>
        <h1 style={{ fontSize: 96, fontWeight: 800, margin: 0, lineHeight: 1.05 }}>
          {slide.headline}
        </h1>

        {slide.subhead ? (
          <h2 style={{ fontSize: 48, fontWeight: 400, marginTop: 32, opacity: 0.85 }}>
            {slide.subhead}
          </h2>
        ) : null}

        {slide.bullets.length > 0 ? (
          <ul
            style={{
              listStyle: "none",
              padding: 0,
              marginTop: 56,
              fontSize: 44,
              lineHeight: 1.7,
              display: "inline-block",
              textAlign: "left",
            }}
          >
            {slide.bullets.map((b, i) => (
              <li key={i}>• {b}</li>
            ))}
          </ul>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
