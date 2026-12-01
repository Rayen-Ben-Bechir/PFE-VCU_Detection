import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { roadDamageClasses, streetSignClasses } from "../data/classes";
import { getFrame, getFrameConfidence, getRoadDamageFrameImage, listFrames } from "../lib/roadDamageApi";
import RoadDamageFrameImage from "../features/road-damage/frames/ui/RoadDamageFrameImage";
import FrameDiagnosisDialog, { type FrameDiagnosisDialogFrame } from "../components/FrameDiagnosisDialog";
import { getStreetSignFrameImage, listStreetSignFrames, type StreetSignFrame } from "../lib/streetSignApi";

type FrameItem = {
  id: string;
  frame_number: number;
  classes_found: string[];
  detection_count: number;
  class_name?: string;
  confidence?: number;
  gps?: { lat: number; lng: number };
  created_at: string;
  detections?: Array<Record<string, unknown>>;
};

function fmtLoc(loc?: { lat: number; lon: number }) {
  if (!loc) return "—";
  return `${loc.lat.toFixed(6)} , ${loc.lon.toFixed(6)}`;
}

function fmtDate(iso?: string) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-US", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function fmtStreetSignGps(frame: StreetSignFrame) {
  const latitude = frame.gps?.latitude ?? frame.gps?.lat;
  const longitude = frame.gps?.longitude ?? frame.gps?.lng;
  return typeof latitude === "number" && typeof longitude === "number" ? `${latitude.toFixed(6)}, ${longitude.toFixed(6)}` : "—";
}

function unwrapList<T>(data: T[] | { items?: T[]; frames?: T[]; data?: T[] } | null | undefined): T[] {
  if (Array.isArray(data)) {
    return data;
  }

  if (data && typeof data === "object") {
    const typed = data as { items?: T[]; frames?: T[]; data?: T[] };
    return typed.items ?? typed.frames ?? typed.data ?? [];
  }

  return [];
}

function getStoredClassName(frame: Record<string, unknown>): string {
  const directClass = frame.class_name ?? frame.className;
  if (typeof directClass === "string" && directClass.trim()) {
    return directClass.trim();
  }

  const detections = frame.detections;
  if (Array.isArray(detections) && detections.length > 0) {
    const first = detections[0];
    if (first && typeof first === "object") {
      const typed = first as Record<string, unknown>;
      const detectedClass = typed.class_name ?? typed.className ?? typed.class ?? typed.label ?? typed.name;
      if (typeof detectedClass === "string" && detectedClass.trim()) {
        return detectedClass.trim();
      }
    }
  }

  const fromFound = frame.classes_found ?? frame.classesFound;
  if (Array.isArray(fromFound) && fromFound.length > 0) {
    const first = fromFound[0];
    if (typeof first === "string" && first.trim()) {
      return first.trim();
    }
  }

  return "";
}

async function resolveFrameClass(frame: FrameItem): Promise<FrameItem> {
  if (frame.class_name && frame.class_name.trim()) {
    return frame;
  }

  if (!frame.id) {
    return frame;
  }

  try {
    const detail = await getFrame(frame.id);
    const resolved = getStoredClassName(detail as unknown as Record<string, unknown>);
    if (resolved) {
      return { ...frame, class_name: resolved };
    }
  } catch {
    // Keep the original frame when the detail fetch fails.
  }

  return frame;
}

function StreetImage({ frameId, alt }: { frameId: string; alt: string }) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let active = true;
    let objectUrl = "";
    getStreetSignFrameImage(frameId).then((value) => {
      objectUrl = value;
      if (active) setUrl(value); else URL.revokeObjectURL(value);
    }).catch(() => {});
    return () => { active = false; if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [frameId]);
  return url ? <img src={url} alt={alt} style={{ display: "block", width: "100%", height: "auto" }} /> : <div className="itemMeta">Loading image…</div>;
}

function StreetSignDetections({ selected, base }: { selected?: { name: string; ar: string }; base: string }) {
  const [frames, setFrames] = useState<StreetSignFrame[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let cancelled = false;
    listStreetSignFrames({ limit: 500 }).then((data) => {
      const source = Array.isArray(data) ? data : data.items ?? data.frames ?? [];
      const filtered = source.filter((frame) => !selected || frame.classes_found?.some((name) => name.toLowerCase() === selected.name.toLowerCase()));
      if (!cancelled) setFrames(filtered);
    }).catch((reason: Error) => { if (!cancelled) setError(reason.message); }).finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [selected]);
  return <div className="center"><section className="panel"><Link to={base} className="pill">Back to classes</Link><h2 className="h1" style={{ fontSize: 28, marginTop: 10 }}>{selected?.ar ?? "Street-sign detections"}</h2><p className="p">Live detections saved by the street-sign backend.</p>{error ? <div className="item" style={{ border: "1px solid #e74c3c" }}>{error}</div> : null}{loading ? <div className="item">Loading…</div> : null}{!loading && !error && frames.length === 0 ? <div className="item">No detections yet.</div> : null}<div className="detGrid">{frames.map((frame) => { const id = frame.frame_id; return <article key={id} className="detCard"><StreetImage frameId={id} alt={`Frame ${frame.frame_number ?? id}`} /><div className="detBody"><div className="itemName">Frame #{frame.frame_number ?? "—"}</div><div className="itemMeta">{frame.classes_found?.join(", ")}</div><div className="itemMeta">GPS: {fmtStreetSignGps(frame)}</div><Link className="btn" to={`/street-signs/frames/${id}`} style={{ marginTop: 12 }}>Open</Link></div></article>; })}</div></section></div>;
}

export default function Detections({ domain }: { domain: "street-signs" | "road-damage" }) {
  const { classId } = useParams();
  const cid = Number(classId);
  const isRoadDamage = domain === "road-damage";

  const classList = domain === "street-signs" ? streetSignClasses : roadDamageClasses;
  const selected = classList.find((item) => item.id === cid);
  const base = domain === "street-signs" ? "/street-signs/classes" : "/road-damage/classes";

  if (domain === "street-signs") {
    return <StreetSignDetections selected={selected} base={base} />;
  }

  const [frames, setFrames] = useState<FrameItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeFrame, setActiveFrame] = useState<FrameDiagnosisDialogFrame | null>(null);

  useEffect(() => {
    if (!isRoadDamage || !selected) {
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    listFrames({ limit: 500 })
      .then((data) => {
        if (cancelled) return;

        const normalized: FrameItem[] = unwrapList(data as any).map((frame: any) => ({
            id: frame.id ?? frame._id ?? frame.frame_id ?? frame.frameId ?? "",
            frame_number: frame.frame_number ?? frame.frameNumber ?? 0,
            classes_found: frame.classes_found ?? frame.classesFound ?? [],
            detection_count: frame.detection_count ?? frame.detectionCount ?? frame.detections?.length ?? 0,
            class_name: getStoredClassName(frame),
            gps: frame.gps ?? undefined,
            created_at: frame.created_at ?? frame.createdAt ?? "",
            detections: frame.detections ?? [],
            confidence: getFrameConfidence(frame),
          }));

        Promise.all(normalized.map(resolveFrameClass))
          .then((resolvedFrames) =>
            resolvedFrames.filter(
              (frame) => frame.class_name?.trim().toLowerCase() === selected.name.trim().toLowerCase(),
            ),
          )
          .then((resolvedFrames) => {
            if (!cancelled) {
              setFrames(resolvedFrames);
            }
          });
      })
      .catch((err: Error) => {
        if (!cancelled) {
          setError(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [isRoadDamage, selected]);

  const items = frames;
  const count = items.length;

  function openFrameDialog(item: FrameDiagnosisDialogFrame) {
    setActiveFrame(item);
  }

  async function openRoadDamageFrameDialog(item: Omit<FrameDiagnosisDialogFrame, "imageUrl">) {
    try {
      const imageUrl = await getRoadDamageFrameImage(item.id);
      openFrameDialog({ ...item, imageUrl });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load the authenticated frame image.");
    }
  }

  return (
    <div className="center">
      <section className="panel">
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <div className="itemMeta">
              <Link to={base} className="pill">
                Back to classes
              </Link>
            </div>

            <h2 className="h1" style={{ fontSize: 28, marginTop: 10 }}>
              {selected ? selected.ar : `Class ${cid}`}
            </h2>
            <div className="itemMeta" style={{ marginTop: 6 }}>
              {selected ? `Model label: ${selected.name}` : ""}
            </div>

            <p className="p">
              {isRoadDamage
                ? "These are the saved detections for this exact damage class only."
                : "These are the saved detections for the selected street-sign class."}
            </p>
          </div>

          <div className="item" style={{ minWidth: 160 }}>
            <div className="itemMeta">Detections</div>
            <div style={{ fontSize: 22, fontWeight: 800 }}>{loading ? "..." : count}</div>
          </div>
        </div>

        {isRoadDamage && loading ? (
          <div className="item" style={{ marginTop: 18, padding: 18 }}>
            <div className="itemName">Loading...</div>
          </div>
        ) : null}

        {isRoadDamage && error ? (
          <div className="item" style={{ marginTop: 18, padding: 18, border: "1px solid #e74c3c" }}>
            <div className="itemName" style={{ color: "#e74c3c" }}>
              Load error
            </div>
            <div className="itemMeta">{error}</div>
          </div>
        ) : null}

        {!loading && !error && items.length === 0 ? (
          <div className="item" style={{ marginTop: 18, padding: 18 }}>
            <div className="itemName">No detections yet</div>
            <div className="itemMeta">
              {isRoadDamage
                ? "Upload and process a video, or use the live camera, to populate this class."
                : "Replace the demo data with your real street-sign detections."}
            </div>
          </div>
        ) : null}

        {!loading && items.length > 0 ? (
          <div className="detGrid">
            {items.map((item) => {
              const roadFrame = item as FrameItem;
              const imageName = isRoadDamage
                ? `frame_${String(roadFrame?.frame_number ?? 0).padStart(6, "0")}.jpg`
                : "";
              const className = isRoadDamage
                ? roadFrame?.class_name || selected?.ar || ""
                : "";
              const date = isRoadDamage ? fmtDate(roadFrame?.created_at) : "";
              const location = isRoadDamage
                ? roadFrame?.gps
                  ? { lat: roadFrame.gps.lat, lon: roadFrame.gps.lng }
                  : undefined
                : undefined;
              const confidence = isRoadDamage ? roadFrame?.confidence : undefined;

              return (
                <article key={item.id} className="detCard">
                  {isRoadDamage ? (
                    <RoadDamageFrameImage
                      frameId={roadFrame?.id ?? item.id}
                      alt={imageName}
                      style={{ display: "block", width: "100%", height: "auto" }}
                    />
                  ) : null}
                  <div className="detBody">
                    <div className="itemTop">
                      <div>
                        <div className="itemName">{imageName}</div>
                        <div className="itemMeta">{className}</div>
                      </div>
                      {confidence !== undefined ? <span className="badge">Confidence {Math.round(confidence * 100)}%</span> : null}
                    </div>

                    <div className="kv">
                      <div className="k">Date</div>
                      <div className="v">{date}</div>
                      <div className="k">Location</div>
                      <div className="v">{fmtLoc(location)}</div>
                    </div>

                    <div style={{ marginTop: 12, display: "flex", gap: 10 }}>
                      <button
                        type="button"
                        className="btn"
                        onClick={() =>
                          void openRoadDamageFrameDialog({
                            id: item.id,
                            imageName,
                            className,
                            date,
                            location: location ? { lat: location.lat, lon: location.lon } : undefined,
                            detectionCount: roadFrame?.detection_count,
                            confidence,
                            diagnosisEnabled: isRoadDamage,
                          })
                        }
                      >
                        Open
                      </button>
                      <button
                        className="btn secondary"
                        disabled={!location}
                        onClick={() => {
                          if (!location) return;
                          window.open(`https://www.google.com/maps?q=${location.lat},${location.lon}`, "_blank", "noopener,noreferrer");
                        }}
                      >
                        Map
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        ) : null}
      </section>

      <FrameDiagnosisDialog open={Boolean(activeFrame)} frame={activeFrame} onClose={() => setActiveFrame(null)} />
    </div>
  );
}
