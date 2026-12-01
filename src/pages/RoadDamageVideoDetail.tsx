import { Link, useParams } from "react-router-dom";
import { formatFrameName, getFrameConfidence } from "../lib/roadDamageApi";
import { roadDamageClasses } from "../data/classes";
import { useVideoDetail } from "../features/road-damage/videos/model/useVideoDetail";

function classAr(name: string) {
  const found = roadDamageClasses.find((c) => c.name === name);
  return found?.ar ?? name;
}

function fmtDate(iso?: string) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("ar-TN", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function RoadDamageVideoDetail() {
  const { videoId = "" } = useParams();
  const { video, summary, frames, loading, error } = useVideoDetail(videoId);

  if (loading) {
    return (
      <div className="center">
        <section className="panel">
          <div className="item" style={{ padding: 18 }}>
            <div className="itemName">جارٍ تحميل تفاصيل الفيديو…</div>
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
            <div className="itemName" style={{ color: "#e74c3c" }}>خطأ</div>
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
            <h2 className="h1" style={{ fontSize: 28 }}>تفاصيل الفيديو</h2>
            <p className="p">بيانات الفيديو وملخص التنبؤ والإطارات المحفوظة لهذا الرفع.</p>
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
            <div className="itemName">ملخص المعالجة</div>
            {summary ? (
              <div className="kv" style={{ marginTop: 10 }}>
                <div className="k">إطارات الفيديو</div>
                <div className="v">{summary.total_video_frames}</div>
                <div className="k">الإطارات المحفوظة</div>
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
          <h3 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px" }}>الإطارات المحفوظة</h3>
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
