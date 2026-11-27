import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { streetSignClasses } from "../data/classes";
import { formatStreetSignFrameName, getStreetSignFrameClassNames, getStreetSignFrameImage, listStreetSignFrames, listStreetSignSessions, listStreetSignVideos, getStreetSignSessionFrames, type StreetSignFrame, type StreetSignVideo } from "../lib/streetSignApi";

function Image({ id }: { id: string }) {
  const [url, setUrl] = useState("");
  useEffect(() => { let active = true; let current = ""; getStreetSignFrameImage(id).then((value) => { current = value; if (active) setUrl(value); }).catch(() => {}); return () => { active = false; if (current) URL.revokeObjectURL(current); }; }, [id]);
  return url ? <img src={url} alt="Annotated street-sign detection" style={{ display: "block", width: "100%" }} /> : <div className="itemMeta">Loading image…</div>;
}

export function StreetSignClasses() {
  return <div className="center"><section className="panel"><h1 className="h1">Street-sign classes</h1><p className="p">Street-sign model classes only. These are separate from road-damage classes.</p><div className="listGrid">{streetSignClasses.map((item) => <Link key={item.id} to={`/street-signs/classes/${item.id}`} className="item"><div className="itemName">{item.ar}</div><div className="itemMeta">{item.name}</div></Link>)}</div></section></div>;
}

export function StreetSignClassDetections() {
  const { classId = "" } = useParams();
  const selected = streetSignClasses.find((item) => item.id === Number(classId));
  const [frames, setFrames] = useState<StreetSignFrame[]>([]); const [videos, setVideos] = useState<StreetSignVideo[]>([]); const [sessions, setSessions] = useState<Array<Record<string, unknown>>>([]); const [error, setError] = useState<string | null>(null); const [loading, setLoading] = useState(true);
  useEffect(() => { let active = true; Promise.all([listStreetSignFrames({ limit: 500 }), listStreetSignVideos(), listStreetSignSessions()]).then(async ([response, videoResponse, sessionResponse]) => { const saved = Array.isArray(response) ? response : response.items ?? response.frames ?? []; const sessionList = Array.isArray(sessionResponse) ? sessionResponse : sessionResponse.sessions ?? []; const liveLists = await Promise.all(sessionList.map(async (session) => { const id = String(session.session_id ?? session.id ?? session._id ?? ""); if (!id) return []; try { const result = await getStreetSignSessionFrames(id); return Array.isArray(result) ? result : result.frames ?? []; } catch { return []; } })); const all = new Map<string, StreetSignFrame>(); [...saved, ...liveLists.flat()].forEach((frame) => all.set(frame.frame_id, frame)); const matches = [...all.values()].filter((frame) => selected && getStreetSignFrameClassNames(frame).some((name) => name.trim().toLowerCase() === selected.name.toLowerCase())); if (active) { setFrames(matches); setVideos(Array.isArray(videoResponse) ? videoResponse : videoResponse.items ?? videoResponse.videos ?? []); setSessions(sessionList); } }).catch((reason: Error) => { if (active) setError(reason.message); }).finally(() => { if (active) setLoading(false); }); return () => { active = false; }; }, [selected]);
  const videoNames = new Map(videos.map((video) => [video.video_id, video.filename ?? video.video_id]));
  const sessionTimes = new Map(sessions.map((session) => [String(session.session_id ?? session.id ?? session._id ?? ""), String(session.started_at ?? session.created_at ?? "")]));
  return <div className="center"><section className="panel"><Link to="/street-signs/classes" className="pill">Back to street-sign classes</Link><h1 className="h1">{selected?.ar ?? "Street-sign class"}</h1><div className="itemMeta">Model label: {selected?.name ?? "Unknown"}</div>{error ? <div className="item" style={{ marginTop: 16, border: "1px solid #e74c3c" }}>{error}</div> : null}{loading ? <div className="item" style={{ marginTop: 16 }}>Loading detections…</div> : null}{!loading && !error && frames.length === 0 ? <div className="item" style={{ marginTop: 16 }}>No saved detections for this street-sign class.</div> : null}<div className="detGrid" style={{ marginTop: 16 }}>{frames.map((frame) => <Link key={frame.frame_id} to={`/street-signs/frames/${frame.frame_id}`} className="detCard" style={{ color: "inherit" }}><Image id={frame.frame_id} /><div className="detBody"><div className="itemName">{formatStreetSignFrameName(frame, { videoName: videoNames.get(frame.video_id ?? ""), sessionStartedAt: sessionTimes.get(frame.session_id ?? "") })}</div><div className="itemMeta">{getStreetSignFrameClassNames(frame).join(", ")}</div></div></Link>)}</div></section></div>;
}
