import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { formatFrameName, formatLiveSessionName, getCameraSessionFrames, getFrameConfidence, listCameraSessions, type CameraSession, type FrameItem } from "../lib/roadDamageApi";
import { roadDamageClasses } from "../data/classes";

function classAr(name: string) {
  const found = roadDamageClasses.find((c) => c.name === name);
  return found?.ar ?? name;
}

function fmtDate(iso?: string) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function fmtDuration(start?: string, end?: string) {
  if (!start || !end) return "—";
  const seconds = Math.round((new Date(end).getTime() - new Date(start).getTime()) / 1000);
  if (seconds < 60) return `${seconds}s`;
  return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}

function unwrapList<T>(data: T[] | { items?: T[]; sessions?: T[]; frames?: T[]; data?: T[] } | null | undefined): T[] {
  if (Array.isArray(data)) {
    return data;
  }

  if (data && typeof data === "object") {
    const typed = data as { items?: T[]; sessions?: T[]; frames?: T[]; data?: T[] };
    return typed.items ?? typed.sessions ?? typed.frames ?? typed.data ?? [];
  }

  return [];
}

export default function RoadDamageCameraSessions() {
  const [sessions, setSessions] = useState<CameraSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedSession, setSelectedSession] = useState<string | null>(null);
  const [frames, setFrames] = useState<FrameItem[]>([]);
  const [framesLoading, setFramesLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        const data = await listCameraSessions();
        if (cancelled) return;
        const list = unwrapList(data).map((session: any) => ({
          id: session.id ?? session._id ?? session.session_id ?? "",
          session_id: session.session_id ?? session.id ?? session._id ?? "",
          frame_count: session.frame_count ?? 0,
          total_detections: session.total_detections ?? 0,
          started_at: session.started_at ?? session.created_at ?? "",
          ended_at: session.ended_at ?? "",
          gps_start: session.gps_start,
          gps_end: session.gps_end,
          status: session.status ?? "unknown",
        }));
        setSessions(list);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load camera sessions");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleSelectSession(sessionId: string) {
    if (selectedSession === sessionId) {
      setSelectedSession(null);
      setFrames([]);
      return;
    }

    setSelectedSession(sessionId);
    setFramesLoading(true);
    setFrames([]);

    try {
      const data = await getCameraSessionFrames(sessionId, 0, 200);
      const list = unwrapList(data).map((frame: any) => ({
        id: frame.id ?? frame._id ?? frame.frame_id ?? frame.frameId ?? "",
        video_id: frame.video_id ?? "",
        session_id: frame.session_id ?? sessionId,
        source_name: formatLiveSessionName(frame.created_at),
        frame_number: frame.frame_number ?? 0,
        class_name: frame.class_name ?? "",
        confidence: getFrameConfidence(frame),
        image_path: frame.image_path ?? "",
        gps: frame.gps,
        created_at: frame.created_at ?? "",
      }));
      setFrames(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load session frames");
    } finally {
      setFramesLoading(false);
    }
  }

  return (
    <div className="center" style={{ placeItems: "start" }}>
      <section className="panel" style={{ marginTop: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <h2 className="h1" style={{ fontSize: 28 }}>Camera Sessions</h2>
            <p className="p">Browse historical live sessions and the saved frames for each session.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <Link to="/road-damage/camera" className="pill">Camera</Link>
            <Link to="/road-damage/dashboard" className="pill">Dashboard</Link>
          </div>
        </div>

        {error ? (
          <div style={{ marginTop: 16, padding: 12, borderRadius: 12, border: "1px solid rgba(220,38,38,0.18)", background: "rgba(220,38,38,0.08)", color: "#991b1b" }}>
            {error}
          </div>
        ) : null}

        {loading ? (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div className="itemName">Loading sessions…</div>
          </div>
        ) : sessions.length === 0 ? (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div className="itemName">No sessions yet</div>
            <div className="itemMeta" style={{ marginTop: 6 }}>
              Start a live camera session to see history here.
            </div>
          </div>
        ) : (
          <div style={{ marginTop: 18 }}>
            <div className="listGrid">
              {sessions.map((session) => {
                const active = selectedSession === (session.session_id || session.id);
                return (
                  <div key={session.id}>
                    <button
                      type="button"
                      onClick={() => handleSelectSession(session.session_id || session.id)}
                      style={{ width: "100%", textAlign: "left", border: "none", background: "none", padding: 0, cursor: "pointer" }}
                    >
                      <div className="item" style={{ borderColor: active ? "var(--accent)" : undefined }}>
                        <div className="itemTop">
                          <div>
                            <div className="itemName">{formatLiveSessionName(session.started_at)}</div>
                            <div className="itemMeta">{fmtDate(session.started_at)}</div>
                          </div>
                          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                            <span className="badge">{session.total_detections ?? 0} detections</span>
                          </div>
                        </div>
                        <div className="kv" style={{ marginTop: 8 }}>
                          <div className="k">Duration</div>
                          <div className="v">{fmtDuration(session.started_at, session.ended_at)}</div>
                          {session.gps_start ? (
                            <>
                              <div className="k">Start GPS</div>
                              <div className="v">
                                {session.gps_start.lat?.toFixed(6)}, {session.gps_start.lng?.toFixed(6)}
                              </div>
                            </>
                          ) : null}
                        </div>
                      </div>
                    </button>

                    {active ? (
                      <div style={{ marginTop: 8, marginBottom: 12 }}>
                        {framesLoading ? (
                          <div className="item" style={{ padding: 14, textAlign: "center" }}>
                            <div className="itemName">Loading frames…</div>
                          </div>
                        ) : frames.length === 0 ? (
                          <div className="item" style={{ padding: 14, textAlign: "center" }}>
                            <div className="itemMeta">No saved frames for this session</div>
                          </div>
                        ) : (
                          <div className="detGrid">
                            {frames.map((frame) => (
                              <Link
                                key={frame.id}
                                to={`/road-damage/frames/${frame.id}`}
                                className="detCard sessionFrameCard"
                                aria-label={`Open details for ${formatFrameName(frame)}`}
                              >
                                <div style={{ padding: 14, background: "#f8fafc", borderBottom: "1px solid var(--border)" }}>
                                  <div className="itemTop">
                                    <div className="sessionFrameTitle">
                                      <div className="itemName" title={formatFrameName(frame)}>{formatFrameName(frame)}</div>
                                      <div className="itemMeta">{fmtDate(frame.created_at)}</div>
                                    </div>
                                    {frame.class_name ? (
                                      <span className="badge" style={{ marginTop: 0 }}>
                                        {classAr(frame.class_name)}
                                      </span>
                                    ) : null}
                                  </div>
                                </div>
                                <div className="detBody">
                                  {getFrameConfidence(frame) !== undefined ? (
                                    <div className="kv">
                                      <div className="k">Confidence</div>
                                      <div className="v">{Math.round(getFrameConfidence(frame)! * 100)}%</div>
                                    </div>
                                  ) : null}
                                  {frame.gps ? (
                                    <div style={{ marginTop: 8, fontSize: 12, color: "var(--muted)" }}>
                                      📍 {frame.gps.lat?.toFixed(6)}, {frame.gps.lng?.toFixed(6)}
                                    </div>
                                  ) : null}
                                  <div className="sessionFrameDetails">View details <span>←</span></div>
                                </div>
                              </Link>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
