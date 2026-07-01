import { Composition } from "remotion";
import { VideoSchema } from "./schema";
import { VslVideo } from "./VslVideo";
import rawVideo from "./video.json";

// Validate the enriched JSON at load time — bad input fails here, not mid-render.
const video = VideoSchema.parse(rawVideo);

const totalFrames = video.slides.reduce(
  (sum, s) => sum + Math.round((s.duration_seconds as number) * video.fps),
  0,
);

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Vsl"
      component={VslVideo as any}
      durationInFrames={Math.max(1, totalFrames)}
      fps={video.fps}
      width={video.width}
      height={video.height}
      defaultProps={{ video } as any}
    />
  );
};
