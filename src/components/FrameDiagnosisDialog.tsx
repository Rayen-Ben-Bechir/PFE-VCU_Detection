import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { createFrameDiagnosis } from "../lib/frameDiagnosisApi";

export type FrameDiagnosisDialogFrame = {
  id: string;
  imageName: string;
  imageUrl: string;
  className: string;
  date?: string;
  location?: { lat: number; lon: number };
  detectionCount?: number;
  confidence?: number;
  diagnosisEnabled?: boolean;
};

type DiagnosisDocument = {
  id?: string;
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
  model_name?: string;
  latency_ms?: number;
  updated_at?: string;
  created_at?: string;
  expires_at?: string;
  status?: string;
};

type Props = {
  open: boolean;
  frame: FrameDiagnosisDialogFrame | null;
  onClose: () => void;
};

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

function fmtNumber(value?: number) {
  if (value === undefined || value === null || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("ar-TN").format(value);
}

function fmtList(list?: string[]) {
  if (!list || list.length === 0) return "—";
  return list.join("، ");
}

function mapUrl(lat: number, lon: number) {
  return `https://www.google.com/maps?q=${lat},${lon}`;
}

export default function FrameDiagnosisDialog({ open, frame, onClose }: Props) {
  const [diagnosis, setDiagnosis] = useState<DiagnosisDocument | null>(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const diagnosisEnabled = frame?.diagnosisEnabled !== false;

  useEffect(() => {
    const currentFrame = frame;
    const frameId = frame?.id;

    if (!open || !currentFrame || !frameId) {
      setDiagnosis(null);
      setError(null);
      setLoading(false);
      setAnalyzing(false);
      return;
    }

    if (!diagnosisEnabled) {
      setDiagnosis(null);
      setError(null);
      setLoading(false);
      setAnalyzing(false);
      return;
    }

    const diagnosisFrameId = currentFrame.id;
    let cancelled = false;

    async function loadDiagnosis() {
      setLoading(true);
      setError(null);
      try {
        const data = await createFrameDiagnosis(diagnosisFrameId, false);
        if (!cancelled) {
          setDiagnosis(data as DiagnosisDocument);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "تعذر تحميل التشخيص.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadDiagnosis();

    return () => {
      cancelled = true;
    };
  }, [open, frame, diagnosisEnabled]);

  useEffect(() => {
    if (!open) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  async function handleAnalyze(forceRefresh = false) {
    if (!frame || !diagnosisEnabled) return;

    setAnalyzing(true);
    setError(null);

    try {
      const data = await createFrameDiagnosis(frame.id, forceRefresh);
      setDiagnosis(data as DiagnosisDocument);
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر إنشاء التشخيص.");
    } finally {
      setAnalyzing(false);
    }
  }

  if (!open || !frame) {
    return null;
  }

  const hasDiagnosis = Boolean(diagnosis);
  const locationLabel = frame.location ? `${frame.location.lat.toFixed(6)}, ${frame.location.lon.toFixed(6)}` : "—";
  const mapLink = frame.location ? mapUrl(frame.location.lat, frame.location.lon) : null;

  return createPortal(
    <div
      className="dialogOverlay"
      role="presentation"
      onClick={onClose}
    >
      <section
        className="dialogPanel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="frame-diagnosis-title"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="dialogHeader">
          <div>
            <div className="dialogKicker">تقدير إصلاح أولي</div>
            <h3 id="frame-diagnosis-title" className="dialogTitle">
              {frame.imageName}
            </h3>
            <div className="dialogSubtitle">{frame.className}</div>
          </div>

          <button type="button" className="dialogClose" onClick={onClose} aria-label="إغلاق النافذة">
            ×
          </button>
        </div>

        <div className="dialogGrid">
          <div className="dialogMedia">
            <img className="dialogImage" src={frame.imageUrl} alt={frame.imageName} />

            <div className="dialogMetaStrip">
              <span className="badge">الإطار {frame.imageName}</span>
              {frame.detectionCount !== undefined ? <span className="badge">{frame.detectionCount} كشف</span> : null}
              {frame.confidence !== undefined ? <span className="badge">الثقة {Math.round(frame.confidence * 100)}%</span> : null}
            </div>

            <div className="dialogSection">
              <div className="dialogSectionTitle">معلومات الإطار</div>
              <div className="dialogMetaList">
                <div className="dialogMetaItem">
                  <span>التاريخ</span>
                  <strong>{frame.date ?? "—"}</strong>
                </div>
                <div className="dialogMetaItem">
                  <span>الموقع</span>
                  <strong>{locationLabel}</strong>
                </div>
              </div>

              {mapLink ? (
                <a className="btn secondary dialogAction" href={mapLink} target="_blank" rel="noreferrer">
                  فتح الموقع
                </a>
              ) : null}
            </div>
          </div>

          <div className="dialogContent">
            {!diagnosisEnabled ? (
              <div className="dialogNotice">
                التشخيص التفصيلي متاح فقط لإطارات أضرار الطريق.
              </div>
            ) : loading ? (
              <div className="dialogLoading">
                <div className="dialogSpinner" />
                <div>جاري تحميل التشخيص المحفوظ...</div>
              </div>
            ) : error ? (
              <div className="dialogNotice error">{error}</div>
            ) : hasDiagnosis ? (
              <>
                <div className="dialogSection">
                  <div className="dialogSectionTitle">ملخص التشخيص</div>
                  <div className="dialogSummaryGrid">
                    <div className="dialogSummaryCard">
                      <span>نوع الضرر</span>
                      <strong>{diagnosis?.damage_type ?? "—"}</strong>
                    </div>
                    <div className="dialogSummaryCard">
                      <span>مستوى الشدة</span>
                      <strong>{diagnosis?.severity_level ?? "—"}</strong>
                    </div>
                    <div className="dialogSummaryCard">
                      <span>مخاطر السلامة</span>
                      <strong>{diagnosis?.safety_risk ?? "—"}</strong>
                    </div>
                    <div className="dialogSummaryCard">
                      <span>فحص ميداني</span>
                      <strong>{diagnosis?.requires_on_site_inspection ? "نعم" : "لا"}</strong>
                    </div>
                  </div>
                </div>

                <div className="dialogSection">
                  <div className="dialogSectionTitle">خطة الإصلاح</div>
                  <p className="dialogParagraph">{diagnosis?.repair_method ?? "—"}</p>
                  <p className="dialogMuted">{diagnosis?.reasoning_summary ?? "—"}</p>
                </div>

                <div className="dialogSection">
                  <div className="dialogSectionTitle">التكلفة والوقت</div>
                  <div className="dialogMetaList">
                    <div className="dialogMetaItem">
                      <span>التكلفة المقدرة</span>
                      <strong>
                        {fmtNumber(diagnosis?.estimated_cost_min)} - {fmtNumber(diagnosis?.estimated_cost_max)} {diagnosis?.currency ?? ""}
                      </strong>
                    </div>
                    <div className="dialogMetaItem">
                      <span>مدة الإصلاح</span>
                      <strong>{fmtNumber(diagnosis?.time_to_repair_hours)} ساعة</strong>
                    </div>
                    <div className="dialogMetaItem">
                      <span>ساعات العمل</span>
                      <strong>{fmtNumber(diagnosis?.labor_hours)} ساعة</strong>
                    </div>
                    <div className="dialogMetaItem">
                      <span>مستوى الثقة</span>
                      <strong>{diagnosis?.confidence_note ?? "—"}</strong>
                    </div>
                  </div>
                </div>

                <div className="dialogSection">
                  <div className="dialogSectionTitle">المواد والمعدات</div>
                  <div className="dialogListBlock">
                    <div>
                      <div className="dialogListLabel">المواد</div>
                      <div className="dialogListValue">{fmtList(diagnosis?.material_list)}</div>
                    </div>
                    <div>
                      <div className="dialogListLabel">المعدات</div>
                      <div className="dialogListValue">{fmtList(diagnosis?.equipment_list)}</div>
                    </div>
                  </div>
                </div>

                <div className="dialogSection dialogDisclaimer">
                  <div className="dialogSectionTitle">تنبيه</div>
                  <p className="dialogParagraph">{diagnosis?.disclaimer ?? "—"}</p>
                </div>

                <div className="dialogFooter">
                  <div className="dialogFooterMeta">
                    <span>النموذج: {diagnosis?.model_name ?? "—"}</span>
                    <span>الزمن: {diagnosis?.latency_ms !== undefined ? `${diagnosis.latency_ms} ms` : "—"}</span>
                    <span>آخر تحديث: {fmtDate(diagnosis?.updated_at ?? diagnosis?.created_at)}</span>
                    <span>ينتهي: {fmtDate(diagnosis?.expires_at)}</span>
                  </div>
                  <div className="dialogActions">
                    <button
                      type="button"
                      className="btn secondary"
                      onClick={() => handleAnalyze(true)}
                      disabled={analyzing}
                    >
                      {analyzing ? "جاري التحديث..." : "تحديث التقدير"}
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <div className="dialogEmpty">
                <div className="dialogNotice">لا توجد تشخيصات محفوظة لهذا الإطار بعد.</div>
                <div className="dialogActions">
                  <button type="button" className="btn" onClick={() => handleAnalyze(false)} disabled={analyzing}>
                    {analyzing ? "جاري التحليل..." : "تحليل الإطار"}
                  </button>
                </div>
              </div>
            )}

            {!error && diagnosisEnabled && !hasDiagnosis && !loading ? (
              <div className="dialogHint">يمكنك إنشاء تشخيص أولي ثم إعادة التحديث لاحقًا إذا أردت قيمة أحدث.</div>
            ) : null}
          </div>
        </div>
      </section>
    </div>
    ,
    document.body
  );
}
