import { useCallback, useEffect, useState } from "react";
import { getPredictionSummary, getVideo, listFrames, type FrameItem, type VideoSummary } from "../../../../lib/roadDamageApi";
import { asRecord, getId, unwrapList } from "../../shared/model/normalizers";

export function useVideoDetail(videoId: string) {
  const [video, setVideo] = useState<Record<string, unknown> | null>(null);
  const [summary, setSummary] = useState<VideoSummary | null>(null);
  const [frames, setFrames] = useState<FrameItem[]>([]);
  const [loading, setLoading] = useState(Boolean(videoId));
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    if (!videoId) { setLoading(false); return; }
    setLoading(true); setError(null);
    try {
      const [videoData, summaryData, framesData] = await Promise.all([getVideo(videoId), getPredictionSummary(videoId).catch(() => null), listFrames({ video_id: videoId })]);
      const videoRecord = asRecord(videoData);
      setVideo(videoRecord); setSummary(summaryData);
      setFrames(unwrapList(framesData).map((frame) => ({ ...frame, id: getId(frame), source_name: String(videoRecord.filename ?? videoRecord.name ?? frame.video_id ?? "UnknownSource") })));
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Failed to load video details"); }
    finally { setLoading(false); }
  }, [videoId]);
  useEffect(() => { void load(); }, [load]);
  return { video, summary, frames, loading, error, reload: load };
}
