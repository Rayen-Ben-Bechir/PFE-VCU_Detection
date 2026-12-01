import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { formatFrameName, formatLiveSessionName, getCameraSessionFrames, getFrameConfidence, listCameraSessions, listFrames, listVideos, type FrameItem } from "../lib/roadDamageApi";
import { roadDamageClasses } from "../data/classes";
import RoadDamageFrameImage from "../features/road-damage/frames/ui/RoadDamageFrameImage";

function classAr(name: string) {
  const found = roadDamageClasses.find((c) => c.name === name);
  return found?.ar ?? name;
}

function unwrapList<T>(data: T[] | { items?: T[]; frames?: T[]; data?: T[] } | null | undefined): T[] {
  if (Array.isArray(data)) return data;
  if (data && typeof data === "object") {
    const typed = data as { items?: T[]; frames?: T[]; data?: T[] };
    return typed.items ?? typed.frames ?? typed.data ?? [];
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

export default function RoadDamageFrames() {
  const [frames, setFrames] = useState<FrameItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        const [data, videosData, sessionsData] = await Promise.all([listFrames({ limit: 100 }), listVideos(0, 100), listCameraSessions()]);
        const videos = unwrapList(videosData);
        const sessions = unwrapList(sessionsData);
        const sourceNames = new Map<string, string>([
          ...videos.map((video: any) => [String(video.id ?? video._id ?? video.video_id), String(video.filename ?? video.name ?? video.id)] as [string, string]),
          ...sessions.map((session: any) => [String(session.id ?? session._id ?? session.session_id), formatLiveSessionName(session.started_at ?? session.created_at)] as [string, string]),
        ]);
        const savedFrames = unwrapList(data).map((frame: any) => ({
            ...frame,
            id: frame.id ?? frame._id ?? frame.frame_id ?? frame.frameId ?? "",
            source_name: sourceNames.get(String(frame.video_id ?? frame.session_id ?? "")),
          }));
        // Live frames are provided by the camera-session endpoint on this backend.
        const sessionFrames = await Promise.all(
          sessions.slice(0, 20).map(async (session: any) => {
            const sessionId = String(session.session_id ?? session.id ?? session._id ?? "");
            if (!sessionId) return [];
            try {
              const response = await getCameraSessionFrames(sessionId, 0, 100);
              return unwrapList(response).map((frame: any) => ({
                ...frame,
                id: frame.id ?? frame._id ?? frame.frame_id ?? frame.frameId ?? "",
                session_id: frame.session_id ?? sessionId,
                source_name: sourceNames.get(sessionId) ?? formatLiveSessionName(session.started_at ?? session.created_at),
              }));
            } catch {
              return [];
            }
          }),
        );
        const uniqueFrames = new Map<string, FrameItem>();
        [...savedFrames, ...sessionFrames.flat()].forEach((frame) => uniqueFrames.set(frame.id, frame));
        const normalized = [...uniqueFrames.values()].sort((a, b) =>
          new Date(b.created_at ?? 0).getTime() - new Date(a.created_at ?? 0).getTime(),
        );
        if (cancelled) return;
        setFrames(normalized);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load frames");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="center" style={{ placeItems: "start" }}>
      <section className="panel" style={{ marginTop: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <h2 className="h1" style={{ fontSize: 28 }}>الإطارات المحفوظة</h2>
            <p className="p">هذه مكتبة الإطارات الخام من الفيديوهات المرفوعة والجلسات المباشرة، وليست مجمعة حسب الصنف.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <Link to="/road-damage/videos" className="pill">الفيديوهات</Link>
            <Link to="/road-damage/dashboard" className="pill">لوحة البيانات</Link>
          </div>
        </div>

        {error ? (
          <div style={{ marginTop: 16, padding: 12, borderRadius: 12, border: "1px solid rgba(220,38,38,0.18)", background: "rgba(220,38,38,0.08)", color: "#991b1b" }}>
            {error}
          </div>
        ) : null}

        {loading ? (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div className="itemName">Loading frames...</div>
          </div>
        ) : frames.length === 0 ? (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div className="itemMeta">No frames yet.</div>
          </div>
        ) : (
          <div className="listGrid" style={{ marginTop: 18 }}>
            {frames.map((frame) => (
              <Link key={frame.id} to={`/road-damage/frames/${frame.id}`} className="item" style={{ color: "inherit" }}>
                <div className="itemTop">
                  <div>
                    <div className="itemName">{formatFrameName(frame)}</div>
                    <div className="itemMeta">{fmtDate(frame.created_at)}</div>
                  </div>
                  {frame.class_name ? <span className="badge">{classAr(frame.class_name)}</span> : null}
                </div>
                <div style={{ marginTop: 12 }}>
                  {frame.id ? (
                    <RoadDamageFrameImage
                      frameId={frame.id}
                      alt={`Frame ${frame.frame_number ?? frame.id}`}
                      style={{ width: "100%", borderRadius: 12, objectFit: "cover", aspectRatio: "16 / 9", border: "1px solid var(--border)" }}
                    />
                  ) : (
                    <div className="itemMeta">No preview available.</div>
                  )}
                </div>
                <div className="kv" style={{ marginTop: 10 }}>
                  <div className="k">GPS</div>
                  <div className="v">
                    {frame.gps ? `${frame.gps.lat?.toFixed(6)}, ${frame.gps.lng?.toFixed(6)}` : "—"}
                  </div>
                  <div className="k">الثقة</div>
                  <div className="v">{getFrameConfidence(frame) !== undefined ? `${Math.round(getFrameConfidence(frame)! * 100)}%` : "—"}</div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
