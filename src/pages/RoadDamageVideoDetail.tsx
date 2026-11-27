import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { formatFrameName, getFrameConfidence, getPredictionSummary, getVideo, listFrames, type FrameItem, type VideoSummary } from "../lib/roadDamageApi";
import { roadDamageClasses } from "../data/classes";

function classAr(name: string) {
  const found = roadDamageClasses.find((c) => c.name === name);
  return found?.ar ?? name;
}

function unwrapList<T>(data: T[] | { items?: T[]; frames?: T[]; videos?: T[] } | null | undefined): T[] {
  if (Array.isArray(data)) return data;
  if (data && typeof data === "object") {
    const typed = data as { items?: T[]; frames?: T[]; videos?: T[] };
    return typed.items ?? typed.frames ?? typed.videos ?? [];
  }
  return [];
}

function fmtDate(iso?: string) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function RoadDamageVideoDetail() {
  const { videoId = "" } = useParams();
  const [video, setVideo] = useState<Record<string, unknown> | null>(null);
  const [summary, setSummary] = useState<VideoSummary | null>(null);
  const [frames, setFrames] = useState<FrameItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        const [videoData, summaryData, framesData] = await Promise.all([
          getVideo(videoId),
          getPredictionSummary(videoId).catch(() => null),
          listFrames({ video_id: videoId }),
        ]);
        if (cancelled) return;
        setVideo(videoData);
        setSummary(summaryData);
        const normalized = unwrapList(framesData).map((frame: any) => ({
            ...frame,
            id: frame.id ?? frame._id ?? frame.frame_id ?? frame.frameId ?? "",
            source_name: String((videoData as any)?.filename ?? (videoData as any)?.name ?? frame.video_id ?? "UnknownSource"),
          }));
        if (cancelled) return;
        setFrames(normalized);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load video details");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    if (videoId) {
      load();
    }

    return () => {
      cancelled = true;
    };
  }, [videoId]);

  if (loading) {
    return (
      <div className="center">
        <section className="panel">
          <div className="item" style={{ padding: 18 }}>
            <div className="itemName">Loading video details…</div>
          </div>
        </section>
      </div>
    );
  }

  if (error) {
    return (
      <div className="center">
        <section className="panel">
          <div className="item" style={{ padding: 18, border: "1px solid #e74c3c" }}>
            <div className="itemName" style={{ color: "#e74c3c" }}>Error</div>
            <div className="itemMeta">{error}</div>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div className="center" style={{ placeItems: "start" }}>
      <section className="panel" style={{ marginTop: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <h2 className="h1" style={{ fontSize: 28 }}>Video detail</h2>
            <p className="p">Metadata, prediction summary, and saved frames for this upload.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <Link to="/road-damage/videos" className="pill">العودة إلى الفيديوهات</Link>
            <Link to="/road-damage/frames" className="pill">الإطارات</Link>
          </div>
        </div>

        <div className="grid2" style={{ marginTop: 18 }}>
          <div className="item">
            <div className="itemName">{String(video?.filename ?? video?.name ?? "Untitled video")}</div>
            <div className="itemMeta">{fmtDate((video as any)?.created_at ?? (video as any)?.createdAt)}</div>
            <div className="kv" style={{ marginTop: 10 }}>
              <div className="k">Status</div>
              <div className="v">{String((video as any)?.status ?? "unknown")}</div>
              <div className="k">Frames</div>
              <div className="v">{String((video as any)?.frame_count ?? (video as any)?.frameCount ?? 0)}</div>
              <div className="k">FPS</div>
              <div className="v">{String((video as any)?.fps ?? 0)}</div>
            </div>
          </div>

          <div className="item">
            <div className="itemName">Processing summary</div>
            {summary ? (
              <div className="kv" style={{ marginTop: 10 }}>
                <div className="k">Video frames</div>
                <div className="v">{summary.total_video_frames}</div>
                <div className="k">Saved frames</div>
                <div className="v">{summary.frames_saved}</div>
                <div className="k">Detections</div>
                <div className="v">{summary.total_detections}</div>
              </div>
            ) : (
              <div className="itemMeta" style={{ marginTop: 8 }}>No summary available yet.</div>
            )}
          </div>
        </div>

        <div style={{ marginTop: 24 }}>
          <h3 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px" }}>Saved frames</h3>
          {frames.length === 0 ? (
            <div className="item" style={{ padding: 18, textAlign: "center" }}>
              <div className="itemMeta">No frames were saved for this video.</div>
            </div>
          ) : (
            <div className="listGrid">
              {frames.map((frame) => (
                <Link key={frame.id} to={`/road-damage/frames/${frame.id}`} className="item" style={{ color: "inherit" }}>
                  <div className="itemTop">
                    <div>
                      <div className="itemName">{formatFrameName(frame)}</div>
                      <div className="itemMeta">{fmtDate(frame.created_at)}</div>
                    </div>
                    {frame.class_name ? <span className="badge">{classAr(frame.class_name)}</span> : null}
                  </div>
                  <div className="kv" style={{ marginTop: 10 }}>
                    <div className="k">الثقة</div>
                    <div className="v">{getFrameConfidence(frame) !== undefined ? `${Math.round(getFrameConfidence(frame)! * 100)}%` : "—"}</div>
                    <div className="k">GPS</div>
                    <div className="v">
                      {frame.gps ? `${frame.gps.lat?.toFixed(6)}, ${frame.gps.lng?.toFixed(6)}` : "—"}
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
