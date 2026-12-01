import { useEffect, useState, type CSSProperties } from "react";
import { getRoadDamageFrameImage } from "../../../../lib/roadDamageApi";

type RoadDamageFrameImageProps = {
  frameId: string;
  alt: string;
  className?: string;
  style?: CSSProperties;
};

/** Fetches a protected image with an Authorization header and revokes its Blob URL on cleanup. */
export default function RoadDamageFrameImage({ frameId, alt, className, style }: RoadDamageFrameImageProps) {
  const [imageUrl, setImageUrl] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let objectUrl: string | null = null;

    void getRoadDamageFrameImage(frameId, controller.signal)
      .then((url) => {
        objectUrl = url;
        setImageUrl(url);
      })
      .catch(() => undefined);

    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [frameId]);

  if (!imageUrl) return <div className={className} style={style}>Loading image…</div>;

  return <img src={imageUrl} alt={alt} className={className} style={style} />;
}
