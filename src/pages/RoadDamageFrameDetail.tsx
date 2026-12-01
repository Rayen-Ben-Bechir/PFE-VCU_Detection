import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { createFrameDiagnosis, getFrameDiagnosis } from "../lib/frameDiagnosisApi";
import { getFrame, getFrameConfidence, getRoadDamageDetection, type FrameItem } from "../lib/roadDamageApi";
import RoadDamageFrameImage from "../features/road-damage/frames/ui/RoadDamageFrameImage";

type DiagnosisDocument = {
  damage_type?: string;
  severity_level?: string;
  repair_method?: string;
  material_list?: string[];
  equipment_list?: string[];
  labor_hours?: number;
  time_to_repair_hours?: number;
  estimated_cost_min?: number;
  estimated_cost_max?: number;
  currency?: string;
  confidence_note?: string;
  safety_risk?: string;
  reasoning_summary?: string;
  disclaimer?: string;
  requires_on_site_inspection?: boolean;
};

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

export default function RoadDamageFrameDetail() {
  const { frameId = "" } = useParams();
  const [frame, setFrame] = useState<FrameItem | null>(null);
  const [diagnosis, setDiagnosis] = useState<DiagnosisDocument | null>(null);
  const [loading, setLoading] = useState(true);
  const [diagnosisLoading, setDiagnosisLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [diagnosisError, setDiagnosisError] = useState<string | null>(null);
  const [repairStatus, setRepairStatus] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        const data = await getFrame(frameId);
        if (cancelled) return;
        setFrame(data);

        getRoadDamageDetection(frameId).then((detection) => {
          if (!cancelled) setRepairStatus(String(detection.repair_status ?? (detection.repair as Record<string, unknown> | undefined)?.status ?? "unrepaired"));
        }).catch(() => undefined);

        try {
          const existing = await getFrameDiagnosis(frameId);
          if (!cancelled) {
            setDiagnosis(existing as DiagnosisDocument);
          }
        } catch (diagnosisErr) {
          if (!cancelled) {
            const status = (diagnosisErr as { status?: number }).status;
            if (status !== 404) {
              setDiagnosisError(diagnosisErr instanceof Error ? diagnosisErr.message : "Failed to load diagnosis");
            }
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load frame");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    if (frameId) {
      load();
    }

    return () => {
      cancelled = true;
    };
  }, [frameId]);

  async function handleAnalyze() {
    setDiagnosisLoading(true);
    setDiagnosisError(null);

    try {
      const data = await createFrameDiagnosis(frameId, false);
      setDiagnosis(data as DiagnosisDocument);
    } catch (err) {
      setDiagnosisError(err instanceof Error ? err.message : "Failed to analyze frame");
    } finally {
      setDiagnosisLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="center">
        <section className="panel">
          <div className="item" style={{ padding: 18 }}>
            <div className="itemName">Loading frame…</div>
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
            <h2 className="h1" style={{ fontSize: 28 }}>تفاصيل الإطار</h2>
            <p className="p">تعرض هذه الصفحة الإطار الخام المحفوظ وبياناته الوصفية ولوحة التشخيص الخاصة به.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <Link to="/road-damage/frames" className="pill">العودة إلى الإطارات</Link>
            <Link to="/road-damage/videos" className="pill">الفيديوهات</Link>
          </div>
        </div>

        <div className="grid2" style={{ marginTop: 18 }}>
          <div className="item">
            <RoadDamageFrameImage
              frameId={frame?.id ?? frameId}
              alt={`Frame ${frame?.frame_number ?? frameId}`}
              style={{ width: "100%", borderRadius: 12, border: "1px solid var(--border)", objectFit: "cover" }}
            />
          </div>

          <div className="item">
            <div className="itemName">البيانات الوصفية</div>
            <div className="kv" style={{ marginTop: 10 }}>
              <div className="k">Frame</div>
              <div className="v">{frame?.frame_number ?? "—"}</div>
              <div className="k">Video</div>
              <div className="v">{frame?.video_id ?? "—"}</div>
              <div className="k">Session</div>
              <div className="v">{frame?.session_id ?? "—"}</div>
              <div className="k">Created</div>
              <div className="v">{fmtDate(frame?.created_at)}</div>
              <div className="k">GPS</div>
              <div className="v">
                {frame?.gps ? `${frame.gps.lat?.toFixed(6)}, ${frame.gps.lng?.toFixed(6)}` : "—"}
              </div>
              <div className="k">الثقة</div>
              <div className="v">{getFrameConfidence(frame ?? {}) !== undefined ? `${Math.round(getFrameConfidence(frame ?? {})! * 100)}%` : "—"}</div>
              <div className="k">حالة الإصلاح</div>
              <div className="v">{repairStatus === "repaired" ? "تم الإصلاح" : repairStatus === "in_progress" ? "قيد الإصلاح" : repairStatus === "scheduled" ? "مجدول للإصلاح" : "غير مُصلح"}</div>
            </div>
          </div>
        </div>

        <div style={{ marginTop: 24 }}>
          <h3 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px" }}>التشخيص</h3>
          {diagnosisError ? (
            <div style={{ marginBottom: 12, color: "#991b1b" }}>{diagnosisError}</div>
          ) : null}
          {diagnosis ? (
            <div className="item">
              <div className="grid2">
                <div className="kv">
                  <div className="k">Damage type</div>
                  <div className="v">{diagnosis.damage_type ?? "—"}</div>
                  <div className="k">Severity</div>
                  <div className="v">{diagnosis.severity_level ?? "—"}</div>
                  <div className="k">Safety risk</div>
                  <div className="v">{diagnosis.safety_risk ?? "—"}</div>
                  <div className="k">Inspection</div>
                  <div className="v">{diagnosis.requires_on_site_inspection ? "Yes" : "No"}</div>
                </div>
                <div className="kv">
                  <div className="k">Repair method</div>
                  <div className="v">{diagnosis.repair_method ?? "—"}</div>
                  <div className="k">Materials</div>
                  <div className="v">{diagnosis.material_list?.join(", ") ?? "—"}</div>
                  <div className="k">Equipment</div>
                  <div className="v">{diagnosis.equipment_list?.join(", ") ?? "—"}</div>
                  <div className="k">Cost</div>
                  <div className="v">
                    {diagnosis.estimated_cost_min !== undefined || diagnosis.estimated_cost_max !== undefined
                      ? `${diagnosis.estimated_cost_min ?? "—"} - ${diagnosis.estimated_cost_max ?? "—"} ${diagnosis.currency ?? ""}`
                      : "—"}
                  </div>
                </div>
              </div>
              <div style={{ marginTop: 12 }}>
                <div className="itemMeta" style={{ whiteSpace: "pre-wrap" }}>{diagnosis.reasoning_summary ?? "—"}</div>
                <div className="itemMeta" style={{ marginTop: 8 }}>{diagnosis.disclaimer ?? ""}</div>
              </div>
            </div>
          ) : (
            <div className="item" style={{ padding: 18 }}>
              <div className="itemMeta">No cached diagnosis yet for this frame.</div>
              <button type="button" className="btn" style={{ marginTop: 12 }} onClick={handleAnalyze} disabled={diagnosisLoading}>
                {diagnosisLoading ? "Analyzing…" : "Analyze"}
              </button>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
