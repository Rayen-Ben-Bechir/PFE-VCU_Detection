import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  uploadVideo,
  listVideos,
  deleteVideo,
  processVideo,
  waitForProcessing,
  getPredictionSummary,
} from "../lib/roadDamageApi";

// ── Types ────────────────────────────────────────────────

type VideoItem = {
  id: string;
  filename: string;
  status: string;
  fps: number;
  frame_count: number;
  created_at: string;
};

type Summary = {
  total_video_frames: number;
  frames_saved: number;
  total_detections: number;
  detections_by_class: Record<string, number>;
};

// ── Helpers ──────────────────────────────────────────────

function fmtDate(iso?: string) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("ar-TN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function statusColor(status: string) {
  switch (status) {
    case "done":
      return { bg: "rgba(22,163,74,0.08)", color: "#166534", border: "rgba(22,163,74,0.2)" };
    case "error":
      return { bg: "rgba(220,38,38,0.08)", color: "#991b1b", border: "rgba(220,38,38,0.18)" };
    case "processing":
      return { bg: "rgba(37,99,235,0.08)", color: "#1d4ed8", border: "rgba(37,99,235,0.18)" };
    default:
      return { bg: "rgba(100,116,139,0.08)", color: "#64748b", border: "rgba(100,116,139,0.18)" };
  }
}

function unwrapList<T>(data: T[] | { items?: T[]; videos?: T[] } | null | undefined): T[] {
  if (Array.isArray(data)) {
    return data;
  }

  if (data && typeof data === "object") {
    const typed = data as { items?: T[]; videos?: T[] };
    return typed.items ?? typed.videos ?? [];
  }

  return [];
}

const STATUS_LABELS: Record<string, string> = {
  uploaded: "مرفوع",
  processing: "قيد المعالجة",
  done: "مكتمل",
  error: "خطأ",
};

// ── Component ────────────────────────────────────────────

export default function RoadDamageUpload() {
  const fileRef = useRef<HTMLInputElement>(null);
  const gpxRef = useRef<HTMLInputElement>(null);
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [summaryVideoId, setSummaryVideoId] = useState<string | null>(null);
  const [videoFileName, setVideoFileName] = useState("");
  const [gpxFileName, setGpxFileName] = useState("");

  // ── Load videos ──────────────────────────────────────
  async function loadVideos() {
    try {
      setError(null);
      const data = await listVideos(0, 50);
      console.log("🔍 [DEBUG loadVideos] raw data from backend:", data);
      // Normalize MongoDB _id → id
      const normalized = unwrapList(data).map((v: any) => ({
        id: v.id ?? v._id ?? "",
        filename: v.filename ?? v.name ?? "",
        status: v.status ?? "uploaded",
        fps: v.fps ?? 0,
        frame_count: v.frame_count ?? v.frameCount ?? 0,
        created_at: v.created_at ?? v.createdAt ?? "",
      }));
      console.log("🔍 [DEBUG loadVideos] normalized videos:", normalized);
      setVideos(normalized);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadVideos();
  }, []);

  // ── Upload ───────────────────────────────────────────
  async function handleUpload() {
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    const gpxFile = gpxRef.current?.files?.[0] ?? null;

    setUploading(true);
    setError(null);
    try {
      await uploadVideo(file, gpxFile);
      if (fileRef.current) fileRef.current.value = "";
      if (gpxRef.current) gpxRef.current.value = "";
      setVideoFileName("");
      setGpxFileName("");
      await loadVideos();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  // ── Process ──────────────────────────────────────────
  async function handleProcess(videoId: string) {
    console.log("🔍 [DEBUG handleProcess] videoId received:", videoId, "type:", typeof videoId);
    setProcessingId(videoId);
    setSummary(null);
    setSummaryVideoId(null);
    try {
      console.log("🔍 [DEBUG handleProcess] calling processVideo with:", videoId);
      await processVideo(videoId);
      console.log("🔍 [DEBUG handleProcess] processVideo OK, now waitForProcessing with:", videoId);
      await waitForProcessing(videoId, () => {
        // optimistically update status in list
        setVideos((prev) =>
          prev.map((v) => (v.id === videoId ? { ...v, status: "processing" } : v))
        );
      });
      console.log("🔍 [DEBUG handleProcess] waitForProcessing done, reloading videos");
      // reload to get final status
      await loadVideos();
      // fetch summary
      console.log("🔍 [DEBUG handleProcess] fetching summary for:", videoId);
      const s = await getPredictionSummary(videoId);
      console.log("🔍 [DEBUG handleProcess] summary result:", s);
      setSummary(s);
      setSummaryVideoId(videoId);
    } catch (err: any) {
      console.error("🔍 [DEBUG handleProcess] ERROR:", err);
      setError(err.message);
    } finally {
      setProcessingId(null);
    }
  }

  // ── Delete ───────────────────────────────────────────
  async function handleDelete(videoId: string) {
    console.log("🔍 [DEBUG handleDelete] videoId received:", videoId, "type:", typeof videoId);
    if (!confirm("هل أنت متأكد من حذف هذا الفيديو؟")) return;
    try {
      setError(null);
      console.log("🔍 [DEBUG handleDelete] calling deleteVideo with:", videoId);
      await deleteVideo(videoId);
      console.log("🔍 [DEBUG handleDelete] deleteVideo OK");
      setVideos((prev) => prev.filter((v) => v.id !== videoId));
      if (summaryVideoId === videoId) {
        setSummary(null);
        setSummaryVideoId(null);
      }
    } catch (err: any) {
      console.error("🔍 [DEBUG handleDelete] ERROR:", err);
      setError(err.message);
    }
  }

  // ── Loading ──────────────────────────────────────────
  if (loading) {
    return (
      <div className="center">
        <section className="panel">
          <div className="item" style={{ padding: 18 }}>
            <div className="itemName">جاري تحميل الفيديوهات…</div>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div className="center" style={{ placeItems: "start" }}>
      <section className="panel" style={{ marginTop: 28 }}>
        {/* Header */}
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <h2 className="h1" style={{ fontSize: 28 }}>رفع فيديو ومعالجته</h2>
            <p className="p">ارفع فيديو لفحص أضرار الطريق باستخدام YOLO.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <Link to="/road-damage/dashboard" className="pill">لوحة البيانات</Link>
            <Link to="/road-damage/classes" className="pill">الأصناف</Link>
          </div>
        </div>

        {/* Error banner */}
        {error && (
          <div
            style={{
              marginTop: 16,
              padding: "12px 14px",
              borderRadius: 12,
              border: "1px solid rgba(220,38,38,0.18)",
              background: "rgba(220,38,38,0.08)",
              color: "#991b1b",
              fontSize: 14,
            }}
          >
            {error}
          </div>
        )}

        {/* Upload form */}
        <div
          style={{
            marginTop: 18,
            padding: 18,
            border: "1px solid var(--border)",
            borderRadius: 16,
            background: "white",
          }}
        >
          <div style={{ fontWeight: 700, marginBottom: 10 }}>رفع فيديو جديد</div>
          <div style={{ marginBottom: 10, fontSize: 13, color: "var(--muted)" }}>
            يمكنك إرفاق ملف GPX اختياريًا ليستخدمه الخادم في توزيع GPS على الإطارات المعالجة.
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "end" }}>
            <label className="field" style={{ flex: 1, minWidth: 200 }}>
              <span>ملف الفيديو</span>
              <input
                ref={fileRef}
                type="file"
                accept="video/*"
                disabled={uploading}
                onChange={(event) => setVideoFileName(event.target.files?.[0]?.name ?? "")}
              />
              <small className="itemMeta">{videoFileName || "لم يتم اختيار فيديو"}</small>
            </label>
            <label className="field" style={{ flex: 1, minWidth: 200 }}>
              <span>ملف مسار GPX (اختياري)</span>
              <input
                ref={gpxRef}
                type="file"
                accept=".gpx,application/gpx+xml,text/xml,application/xml"
                disabled={uploading}
                onChange={(event) => setGpxFileName(event.target.files?.[0]?.name ?? "")}
              />
              <small className="itemMeta">{gpxFileName || "لم يتم اختيار ملف GPX"}</small>
            </label>
            <button
              className="btn"
              onClick={handleUpload}
              disabled={uploading}
            >
              {uploading ? "جاري الرفع…" : "رفع"}
            </button>
          </div>
        </div>

        {/* Summary after processing */}
        {summary && summaryVideoId && (
          <div
            style={{
              marginTop: 18,
              padding: 18,
              border: "1px solid rgba(22,163,74,0.2)",
              borderRadius: 16,
              background: "rgba(22,163,74,0.06)",
            }}
          >
            <div style={{ fontWeight: 700, marginBottom: 8, color: "#166534" }}>
              ✅ اكتملت المعالجة
            </div>
            <div className="kv">
              <div className="k">إطارات الفيديو</div>
              <div className="v">{summary.total_video_frames}</div>
              <div className="k">إطارات محفوظة</div>
              <div className="v">{summary.frames_saved}</div>
              <div className="k">إجمالي الكشوفات</div>
              <div className="v">{summary.total_detections}</div>
            </div>
            {Object.keys(summary.detections_by_class).length > 0 && (
              <div style={{ marginTop: 10 }}>
                <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 6 }}>الكشوفات حسب الصنف:</div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {Object.entries(summary.detections_by_class).map(([cls, count]) => (
                    <span
                      key={cls}
                      className="badge"
                      style={{ marginTop: 0 }}
                    >
                      {cls}: {count}
                    </span>
                  ))}
                </div>
              </div>
            )}
            <div style={{ marginTop: 12 }}>
              <Link to={`/road-damage/classes`} className="pill">
                عرض الكشوفات
              </Link>
            </div>
          </div>
        )}

        {/* Video list */}
        <div style={{ marginTop: 24 }}>
          <h3 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px" }}>
            الفيديوهات المرفوعة ({videos.length})
          </h3>

          {videos.length === 0 ? (
            <div className="item" style={{ padding: 18, textAlign: "center" }}>
              <div className="itemMeta">لا توجد فيديوهات مرفوعة بعد.</div>
            </div>
          ) : (
            <div className="listGrid">
              {videos.map((v) => {
                const sc = statusColor(v.status);
                return (
                  <div key={v.id} className="item">
                    <div className="itemTop">
                      <div style={{ minWidth: 0, flex: 1 }}>
                        <div
                          className="itemName"
                          style={{
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {v.filename}
                        </div>
                        <div className="itemMeta">{fmtDate(v.created_at)}</div>
                      </div>
                      <span
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 6,
                          fontSize: 12,
                          padding: "4px 10px",
                          borderRadius: 999,
                          background: sc.bg,
                          color: sc.color,
                          border: `1px solid ${sc.border}`,
                          whiteSpace: "nowrap",
                        }}
                      >
                        {STATUS_LABELS[v.status] || v.status}
                      </span>
                    </div>

                    <div className="kv" style={{ marginTop: 10 }}>
                      <div className="k">الإطارات</div>
                      <div className="v">{v.frame_count}</div>
                      <div className="k">FPS</div>
                      <div className="v">{v.fps}</div>
                    </div>

                    <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
                      {v.status === "uploaded" && (
                        <button
                          className="btn"
                          style={{ fontSize: 13, padding: "6px 12px" }}
                          onClick={() => handleProcess(v.id)}
                          disabled={processingId === v.id}
                        >
                          {processingId === v.id ? "…" : "تشغيل المعالجة"}
                        </button>
                      )}
                      {v.status === "done" && (
                        <Link
                          to={`/road-damage/videos/${v.id}`}
                          className="btn"
                          style={{ fontSize: 13, padding: "6px 12px" }}
                        >
                          عرض النتائج
                        </Link>
                      )}
                      {v.status === "processing" && (
                        <span
                          style={{
                            fontSize: 13,
                            color: "#1d4ed8",
                            fontWeight: 600,
                          }}
                        >
                          جاري المعالجة…
                        </span>
                      )}
                      <button
                        className="btn secondary"
                        style={{ fontSize: 13, padding: "6px 12px" }}
                        onClick={() => handleDelete(v.id)}
                        disabled={processingId === v.id}
                      >
                        حذف
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Back link */}
        <div style={{ marginTop: 24 }}>
          <Link to="/road-damage/dashboard" className="pill">رجوع إلى لوحة البيانات</Link>
        </div>
      </section>
    </div>
  );
}
