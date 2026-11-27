import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { getAuthSession } from "../lib/auth";
import { formatFrameName, formatLiveSessionName, getCameraWsUrl } from "../lib/roadDamageApi";
import { roadDamageClasses } from "../data/classes";

type Detection = {
  class_id: number;
  class_name: string;
  confidence: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
};

type WsMessage = {
  type?: "result" | "update";
  session_id?: string;
  frame_number: number;
  num_detections?: number;
  detections?: Detection[];
  saved?: boolean;
  image_path?: string;
  gps?: { lat: number; lng: number; alt: number | null; accuracy: number | null; timestamp: string };
  reason?: string;
  error?: string;
};

type GpsFix = {
  lat: number;
  lng: number;
  alt: number | null;
  accuracy: number | null;
  timestamp: string;
};

type GalleryItem = {
  frame_number: number;
  num_detections: number;
  detections: Detection[];
  gps?: { lat: number; lng: number };
  timestamp: string;
};

function classAr(name: string) {
  const found = roadDamageClasses.find((c) => c.name === name);
  return found?.ar ?? name;
}

function fmtTime(iso?: string) {
  if (!iso) return "-";
  const d = new Date(iso);
  return d.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export default function RoadDamageCamera() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const watchIdRef = useRef<number | null>(null);
  const cameraActiveRef = useRef(false);
  const gpsRef = useRef<GpsFix | null>(null);
  const waitingForResponseRef = useRef(false);
  const framesSentRef = useRef(0);
  const sessionNameRef = useRef("");

  const [cameraActive, setCameraActive] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionName, setSessionName] = useState("");
  const [frameCount, setFrameCount] = useState(0);
  const [detectionCount, setDetectionCount] = useState(0);
  const [gps, setGps] = useState<GpsFix | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<WsMessage | null>(null);
  const [gallery, setGallery] = useState<GalleryItem[]>([]);
  const [debugLogs, setDebugLogs] = useState<string[]>([]);
  const [wsState, setWsState] = useState<string>("idle");
  const [sentCount, setSentCount] = useState(0);
  const [lastSendMessage, setLastSendMessage] = useState<string | null>(null);

  function addDebug(msg: string) {
    const ts = new Date().toLocaleTimeString("en-US", { hour12: false });
    setDebugLogs((prev) => [`[${ts}] ${msg}`, ...prev].slice(0, 100));
  }

  function stopEverything() {
    cameraActiveRef.current = false;
    waitingForResponseRef.current = false;

    if (wsRef.current) {
      try {
        if (wsRef.current.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({ command: "stop" }));
        }
      } catch {
        // ignore
      }
      wsRef.current.close();
      wsRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (watchIdRef.current !== null) {
      navigator.geolocation.clearWatch(watchIdRef.current);
      watchIdRef.current = null;
    }

    setCameraActive(false);
  }

  useEffect(() => {
    return () => stopEverything();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!cameraActive || !videoRef.current || !streamRef.current) return;
    videoRef.current.srcObject = streamRef.current;
    videoRef.current.play().catch(() => {});
  }, [cameraActive]);

  const captureFrame = useCallback(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ws = wsRef.current;

    if (!video || !canvas || !ws || ws.readyState !== WebSocket.OPEN) {
      return;
    }

    if (waitingForResponseRef.current) {
      return;
    }

    if (video.videoWidth === 0 || video.videoHeight === 0) {
      return;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.drawImage(video, 0, 0);
    waitingForResponseRef.current = true;

    const dataUrl = canvas.toDataURL("image/jpeg", 0.8);
    const currentGps = gpsRef.current;
    const gpsSnapshot = currentGps
      ? {
          lat: currentGps.lat,
          lng: currentGps.lng,
          alt: currentGps.alt,
          accuracy: currentGps.accuracy,
          timestamp: new Date().toISOString(),
        }
      : undefined;
    const payload = {
      image: dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl,
      gps: gpsSnapshot,
      session_name: sessionNameRef.current,
      frame_name: formatFrameName({ frame_number: framesSentRef.current + 1, source_name: sessionNameRef.current }),
    };

    try {
      ws.send(JSON.stringify(payload));
      framesSentRef.current += 1;
      setSentCount(framesSentRef.current);
      const message = `Frame #${framesSentRef.current} sent to backend for prediction`;
      setLastSendMessage(message);
      addDebug(
        gpsSnapshot
          ? `${message} | GPS ${gpsSnapshot.lat.toFixed(6)}, ${gpsSnapshot.lng.toFixed(6)} (acc ${gpsSnapshot.accuracy ?? "n/a"}m)`
          : `${message} | GPS unavailable`,
      );
    } catch {
      waitingForResponseRef.current = false;
      setLastSendMessage("Failed to send frame to backend");
      addDebug("Failed to send frame to backend");
    }
  }, []);

  async function startCamera() {
    setError(null);
    setSessionId(null);
    const nextSessionName = formatLiveSessionName();
    sessionNameRef.current = nextSessionName;
    setSessionName(nextSessionName);
    setFrameCount(0);
    setDetectionCount(0);
    setLastResult(null);
    setGallery([]);
    setDebugLogs([]);
    setSentCount(0);
    setLastSendMessage(null);
    framesSentRef.current = 0;
    setWsState("connecting");

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      streamRef.current = stream;

      setCameraActive(true);
      cameraActiveRef.current = true;

      if (navigator.geolocation) {
        watchIdRef.current = navigator.geolocation.watchPosition(
          (pos) => {
            const nextGps: GpsFix = {
              lat: pos.coords.latitude,
              lng: pos.coords.longitude,
              alt: pos.coords.altitude,
              accuracy: pos.coords.accuracy,
              timestamp: new Date(pos.timestamp).toISOString(),
            };
            gpsRef.current = nextGps;
            setGps(nextGps);
            addDebug(
              `GPS updated: ${nextGps.lat.toFixed(6)}, ${nextGps.lng.toFixed(6)} | acc ${nextGps.accuracy ?? "n/a"}m | alt ${
                nextGps.alt ?? "n/a"
              }m`,
            );
          },
          (geoError) => {
            addDebug(`GPS error: ${geoError.message}`);
          },
          { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 },
        );
      } else {
        addDebug("Geolocation is not supported in this browser.");
      }

      const token = getAuthSession()?.accessToken;
      const wsUrl = getCameraWsUrl(token);
      if (!token) {
        addDebug("No JWT token was found for the WebSocket connection.");
      }
      addDebug(`WebSocket URL: ${wsUrl}`);

      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setWsState("open");
        addDebug("WebSocket connected.");
        captureFrame();
      };

      ws.onmessage = (event) => {
        waitingForResponseRef.current = false;

        if (cameraActiveRef.current) {
          setTimeout(() => {
            if (cameraActiveRef.current) {
              captureFrame();
            }
          }, 250);
        }

        if (event.data instanceof Blob || event.data instanceof ArrayBuffer) {
          return;
        }

        try {
          const data = JSON.parse(event.data) as WsMessage;
          if (data.error) {
            setError(data.error);
            return;
          }

          if (data.session_id) {
            setSessionId(data.session_id);
          }

          if (data.type === "result" || data.saved) {
            setFrameCount((prev) => prev + 1);
            setDetectionCount((prev) => prev + (data.num_detections ?? 0));
            setLastResult({ ...data, type: data.type ?? "result", saved: true });
            setLastSendMessage(`Backend returned prediction for frame #${data.frame_number}`);
            addDebug(`Backend returned prediction for frame #${data.frame_number}`);
            setGallery((prev) => [
              {
                frame_number: data.frame_number,
                num_detections: data.num_detections ?? 0,
                detections: data.detections ?? [],
                gps: data.gps ? { lat: data.gps.lat, lng: data.gps.lng } : undefined,
                timestamp: data.gps?.timestamp ?? new Date().toISOString(),
              },
              ...prev,
            ].slice(0, 50));
            return;
          }

          if (data.type === "update" || !data.saved) {
            setLastResult({ ...data, type: data.type ?? "update", saved: false });
            setLastSendMessage(`Backend update received for frame #${data.frame_number}`);
            addDebug(`Backend update received for frame #${data.frame_number}`);
            return;
          }

          setLastResult(data);
        } catch {
          // ignore malformed payloads
        }
      };

      ws.onerror = () => {
        setWsState("error");
        setError("WebSocket connection error");
        stopEverything();
      };

      ws.onclose = () => {
        setWsState("closed");
        if (cameraActiveRef.current) {
          setError("WebSocket closed unexpectedly");
          stopEverything();
        }
      };
    } catch (err: any) {
      setCameraActive(false);
      setError(err?.message || "Failed to start camera");
    }
  }

  function handleStop() {
    stopEverything();
  }

  return (
    <div className="center" style={{ placeItems: "start" }}>
      <section className="panel" style={{ marginTop: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <h2 className="h1" style={{ fontSize: 28 }}>Live Camera</h2>
            <p className="p">Capture live frames and send them to the backend over JWT-authenticated WebSocket.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <Link to="/road-damage/dashboard" className="pill">Dashboard</Link>
            <Link to="/road-damage/upload" className="pill">Upload</Link>
          </div>
        </div>

        {error ? (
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
        ) : null}

        <div style={{ marginTop: 18, padding: 18, border: "1px solid var(--border)", borderRadius: 16, background: "white" }}>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            {!cameraActive ? (
              <button className="btn" onClick={startCamera}>
                Start camera
              </button>
            ) : (
              <button className="btn secondary" onClick={handleStop}>
                Stop
              </button>
            )}
            <span className="badge">WS: {wsState}</span>
            <span className="badge">Frames: {frameCount}</span>
            <span className="badge">Detections: {detectionCount}</span>
            <span className="badge">Sent: {sentCount}</span>
          </div>
        </div>

        <canvas ref={canvasRef} style={{ display: "none" }} />

        {cameraActive ? (
          <div style={{ marginTop: 18 }}>
            <div style={{ borderRadius: 16, overflow: "hidden", border: "2px solid rgba(37,99,235,0.25)", marginBottom: 16, background: "#000" }}>
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                style={{
                  width: "100%",
                  maxWidth: 720,
                  height: "auto",
                  display: "block",
                  objectFit: "contain",
                }}
              />
            </div>

            <div style={{ padding: 14, border: "1px solid rgba(37,99,235,0.18)", borderRadius: 12, background: "rgba(37,99,235,0.06)", marginBottom: 16 }}>
              <div style={{ fontWeight: 700, marginBottom: 8, color: "#1d4ed8" }}>Live session</div>
              <div className="kv">
                <div className="k">Session</div>
                <div className="v" style={{ fontSize: 12 }}>{sessionName || (sessionId ? sessionId.slice(-8) : "...")}</div>
                <div className="k">Frames saved</div>
                <div className="v">{frameCount}</div>
                <div className="k">Detections</div>
                <div className="v">{detectionCount}</div>
                <div className="k">GPS</div>
                <div className="v">{gps ? `${gps.lat.toFixed(6)}, ${gps.lng.toFixed(6)}` : "waiting..."}</div>
              </div>
              <div style={{ marginTop: 10, fontSize: 13, color: "#1d4ed8" }}>
                {lastSendMessage ?? "Frames will be confirmed here once they are sent to the backend."}
              </div>
            </div>

            <div
              style={{
                padding: 14,
                border: "1px solid rgba(15,118,110,0.18)",
                borderRadius: 12,
                background: "rgba(15,118,110,0.06)",
                marginBottom: 16,
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: 8, color: "#0f766e" }}>GPS status</div>
              <div className="kv">
                <div className="k">Position</div>
                <div className="v" style={{ fontSize: 12, direction: "ltr" }}>
                  {gps ? `${gps.lat.toFixed(6)}, ${gps.lng.toFixed(6)}` : "waiting for fix..."}
                </div>
                <div className="k">Accuracy</div>
                <div className="v">{gps?.accuracy != null ? `${Math.round(gps.accuracy)} m` : "n/a"}</div>
                <div className="k">Altitude</div>
                <div className="v">{gps?.alt != null ? `${gps.alt.toFixed(1)} m` : "n/a"}</div>
                <div className="k">Last update</div>
                <div className="v" style={{ fontSize: 12, direction: "ltr" }}>
                  {gps ? new Date(gps.timestamp).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "n/a"}
                </div>
              </div>
              <div style={{ marginTop: 10, fontSize: 13, color: "#0f766e" }}>
                {gps
                  ? "This panel reflects the latest browser geolocation fix being attached to each frame."
                  : "No live GPS fix yet. Move the device or check browser location permissions."}
              </div>
            </div>

            <details
              style={{
                padding: 14,
                border: "1px solid rgba(100,116,139,0.2)",
                borderRadius: 12,
                background: "rgba(30,30,30,0.95)",
                color: "#0f0",
                marginBottom: 16,
                fontSize: 12,
                fontFamily: "monospace",
                direction: "ltr",
                maxHeight: 300,
                overflow: "auto",
              }}
            >
              <summary style={{ cursor: "pointer", fontWeight: 700, marginBottom: 8, color: "#ff0" }}>
                Debug Logs ({debugLogs.length}) | WS: {wsState} | Frames sent: {framesSentRef.current}
              </summary>
              {debugLogs.length === 0 ? (
                <div style={{ color: "#888" }}>No logs yet...</div>
              ) : (
                debugLogs.map((line, i) => (
                  <div key={i} style={{ padding: "2px 0", borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
                    {line}
                  </div>
                ))
              )}
            </details>

            {lastResult ? (
              <div
                style={{
                  padding: 14,
                  border: `1px solid ${lastResult.saved ? "rgba(22,163,74,0.2)" : "rgba(100,116,139,0.18)"}`,
                  borderRadius: 12,
                  background: lastResult.saved ? "rgba(22,163,74,0.06)" : "rgba(100,116,139,0.04)",
                  marginBottom: 16,
                }}
              >
                <div style={{ fontWeight: 700, marginBottom: 6, fontSize: 14 }}>
                  {lastResult.type === "update" || !lastResult.saved ? "Update" : "Result"} - frame #{lastResult.frame_number}
                </div>
                {lastResult.saved && lastResult.num_detections !== undefined ? (
                  <div style={{ fontSize: 13, color: "var(--muted)" }}>
                    {lastResult.num_detections} detections
                    {lastResult.detections && lastResult.detections.length > 0 ? (
                      <span>
                        {" - "}
                        {lastResult.detections.map((d) => `${classAr(d.class_name)} (${Math.round(d.confidence * 100)}%)`).join(", ")}
                      </span>
                    ) : null}
                  </div>
                ) : null}
                {!lastResult.saved && lastResult.reason ? (
                  <div style={{ fontSize: 13, color: "var(--muted)" }}>{lastResult.reason}</div>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div style={{ fontSize: 40, marginBottom: 10 }}>Camera</div>
            <div className="itemName">Start the camera to begin sending frames</div>
          </div>
        )}

        {gallery.length > 0 ? (
          <div style={{ marginTop: 24 }}>
            <h3 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px" }}>Saved results ({gallery.length})</h3>
            <div className="detGrid">
              {gallery.map((item, idx) => (
                <div key={`${item.frame_number}-${idx}`} className="detCard">
                  <div style={{ padding: 14, background: "#f8fafc", borderBottom: "1px solid var(--border)" }}>
                    <div className="itemTop">
                      <div>
                        <div className="itemName">{formatFrameName({ frame_number: item.frame_number, source_name: sessionName })}</div>
                        <div className="itemMeta">{fmtTime(item.timestamp)}</div>
                      </div>
                      <span className="badge" style={{ marginTop: 0 }}>
                        {item.num_detections} detections
                      </span>
                    </div>
                  </div>
                  <div className="detBody">
                    {item.detections.map((d, i) => (
                      <div key={i} className="kv" style={{ marginTop: i === 0 ? 0 : 8 }}>
                        <div className="k">{classAr(d.class_name)}</div>
                        <div className="v">{Math.round(d.confidence * 100)}%</div>
                      </div>
                    ))}
                    {item.gps ? (
                      <div style={{ marginTop: 8, fontSize: 12, color: "var(--muted)" }}>
                        GPS: {item.gps.lat.toFixed(6)}, {item.gps.lng.toFixed(6)}
                      </div>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ) : null}
      </section>
    </div>
  );
}
