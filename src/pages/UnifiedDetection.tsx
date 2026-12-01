import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { getAuthSession } from "../lib/auth";
import { getPredictionSummary, listVideos, openRoadDamageCameraSocket, processVideo, uploadVideo, waitForProcessing } from "../lib/roadDamageApi";
import { getStreetSignStatus, openStreetSignCameraSocket, processStreetSignVideo, uploadStreetSignGpx, uploadStreetSignVideo } from "../lib/streetSignApi";

type Model = "road" | "signs";
type Stage = "idle" | "uploading" | "processing" | "done" | "error";
type Progress = Record<Model, { stage: Stage; detail: string }>;

const idle: Progress = { road: { stage: "idle", detail: "Non sélectionné" }, signs: { stage: "idle", detail: "Non sélectionné" } };

export default function UnifiedDetection() {
  const [models, setModels] = useState<Model[]>(["road", "signs"]);
  const [video, setVideo] = useState<File | null>(null);
  const [gpx, setGpx] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [progress, setProgress] = useState<Progress>(idle);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const socketsRef = useRef<Partial<Record<Model, WebSocket>>>({});
  const timerRef = useRef<number | null>(null);
  const [live, setLive] = useState(false);
  const [liveStatus, setLiveStatus] = useState("");
  const [counts, setCounts] = useState<Record<Model, number>>({ road: 0, signs: 0 });

  const selected = (model: Model) => models.includes(model);
  const toggle = (model: Model) => setModels((items) => items.includes(model) ? items.filter((item) => item !== model) : [...items, model]);
  const setModelProgress = (model: Model, stage: Stage, detail: string) => setProgress((current) => ({ ...current, [model]: { stage, detail } }));

  async function followRoad(videoId: string) {
    try {
      setModelProgress("road", "processing", "Road Damage : traitement en cours…");
      await processVideo(videoId);
      await waitForProcessing(videoId, (status) => setModelProgress("road", "processing", `Road Damage : ${status}`));
      const summary = await getPredictionSummary(videoId);
      setModelProgress("road", "done", `Terminé : ${summary.frames_saved} frames sauvegardées, ${summary.total_detections} détections.`);
    } catch (error) { setModelProgress("road", "error", error instanceof Error ? error.message : "Échec du traitement Road Damage."); }
  }

  async function followSigns(videoId: string) {
    try {
      setModelProgress("signs", "processing", "Street Signs : traitement en cours…");
      await processStreetSignVideo(videoId);
      for (;;) {
        await new Promise((resolve) => window.setTimeout(resolve, 2000));
        const status = await getStreetSignStatus(videoId);
        if (status.status === "done") { setModelProgress("signs", "done", "Terminé : consultez les frames et le tableau de bord Signalisation."); return; }
        if (status.status === "error") throw new Error("Le traitement Street Signs a échoué.");
        setModelProgress("signs", "processing", `Street Signs : ${status.status}`);
      }
    } catch (error) { setModelProgress("signs", "error", error instanceof Error ? error.message : "Échec du traitement Street Signs."); }
  }

  async function upload() {
    if (!video || models.length === 0) return;
    setUploading(true); setMessage("");
    setProgress({ road: selected("road") ? { stage: "uploading", detail: "Envoi de la vidéo Road Damage…" } : idle.road, signs: selected("signs") ? { stage: "uploading", detail: "Envoi de la vidéo Street Signs…" } : idle.signs });
    const started: string[] = [];
    try {
      if (selected("road")) {
        const response: any = await uploadVideo(video, gpx);
        let id = String(response?.video_id ?? response?.videoId ?? response?.id ?? response?._id ?? "");
        if (!id) {
          const responseList = await listVideos(0, 100);
          const videos = Array.isArray(responseList) ? responseList : responseList.items ?? responseList.videos ?? [];
          const match: any = videos.find((item: any) => item.filename === video.name) ?? videos[0];
          id = String(match?.id ?? match?._id ?? match?.video_id ?? "");
        }
        if (!id) throw new Error("Road Damage : identifiant de la vidéo introuvable après l’envoi.");
        void followRoad(id);
        started.push("Road Damage");
      }
      if (selected("signs")) {
        const response = await uploadStreetSignVideo(video);
        if (gpx) await uploadStreetSignGpx(response.video_id, gpx);
        void followSigns(response.video_id);
        started.push("Street Signs");
      }
      setMessage(`Le traitement a démarré immédiatement : ${started.join(" + ")}.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Échec de l’envoi du fichier."); }
    finally { setUploading(false); }
  }

  function stopLive() { if (timerRef.current) window.clearInterval(timerRef.current); timerRef.current = null; Object.values(socketsRef.current).forEach((socket) => socket?.close()); socketsRef.current = {}; streamRef.current?.getTracks().forEach((track) => track.stop()); streamRef.current = null; setLive(false); setLiveStatus("Live arrêté"); }
  async function startLive() { if (!models.length) return; try { setLiveStatus("Connexion aux modèles…"); setCounts({ road: 0, signs: 0 }); const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false }); streamRef.current = stream; if (videoRef.current) { videoRef.current.srcObject = stream; await videoRef.current.play(); } const sockets: Partial<Record<Model, WebSocket>> = {}; if (selected("road")) sockets.road = openRoadDamageCameraSocket(getAuthSession()?.accessToken); if (selected("signs")) sockets.signs = openStreetSignCameraSocket(); socketsRef.current = sockets; Object.entries(sockets).forEach(([model, socket]) => { socket!.onmessage = () => setCounts((current) => ({ ...current, [model as Model]: current[model as Model] + 1 })); }); await Promise.all(Object.values(sockets).map((socket) => new Promise<void>((resolve, reject) => { socket!.onopen = () => resolve(); socket!.onerror = () => reject(new Error("Connexion live impossible.")); }))); timerRef.current = window.setInterval(() => { const source = videoRef.current; const canvas = canvasRef.current; if (!source || !canvas || !source.videoWidth) return; canvas.width = source.videoWidth; canvas.height = source.videoHeight; canvas.getContext("2d")?.drawImage(source, 0, 0); const image = canvas.toDataURL("image/jpeg", 0.75).split(",")[1]; if (sockets.road?.readyState === WebSocket.OPEN) sockets.road.send(JSON.stringify({ image })); if (sockets.signs?.readyState === WebSocket.OPEN) sockets.signs.send(JSON.stringify({ image })); }, 1000); setLive(true); setLiveStatus("Live en cours : une capture est envoyée aux modèles sélectionnés."); } catch (error) { stopLive(); setLiveStatus(error instanceof Error ? error.message : "Accès caméra impossible."); } }
  useEffect(() => stopLive, []);

  return <div className="center"><section className="panel" style={{ marginTop: 28 }}><h1 className="h1">Détection unifiée</h1><p className="p">Choisissez un ou deux modèles, puis envoyez une seule vidéo ou démarrez un seul live.</p><div style={{ display: "flex", gap: 10, flexWrap: "wrap", margin: "16px 0" }}><button className={`pill ${selected("road") ? "active" : ""}`} onClick={() => toggle("road")}>أضرار الطرق</button><button className={`pill ${selected("signs") ? "active" : ""}`} onClick={() => toggle("signs")}>إشارات المرور</button></div><div className="grid2"><div className="item"><h2>Importer une vidéo</h2><label className="field"><span>Vidéo</span><input type="file" accept="video/*" disabled={uploading} onChange={(event) => setVideo(event.target.files?.[0] ?? null)} /></label><label className="field"><span>Fichier GPX (optionnel)</span><input type="file" accept=".gpx,application/gpx+xml,text/xml,application/xml" disabled={uploading} onChange={(event) => setGpx(event.target.files?.[0] ?? null)} /></label><div className="itemMeta">{video?.name ?? "Aucune vidéo sélectionnée"}{gpx ? ` · GPX : ${gpx.name}` : ""}</div><button className="btn" style={{ marginTop: 12 }} disabled={!video || !models.length || uploading} onClick={upload}>{uploading ? "جارٍ الإرسال…" : "إرسال ومعالجة"}</button></div><div className="item"><h2>Caméra live</h2><p className="itemMeta">La caméra est ouverte une seule fois ; chaque image est diffusée aux modèles choisis.</p><button className="btn" disabled={!models.length || live} onClick={startLive}>بدء البث المباشر</button><button className="btn secondary" style={{ marginLeft: 8 }} disabled={!live} onClick={stopLive}>إيقاف</button><p className="itemMeta">{liveStatus}</p><div className="itemMeta">Road Damage : {counts.road} réponses · Street Signs : {counts.signs} réponses</div><video ref={videoRef} muted playsInline style={{ width: "100%", marginTop: 12, borderRadius: 12, background: "#111" }} /><canvas ref={canvasRef} hidden /></div></div>{message ? <div className="item" style={{ marginTop: 16 }}>{message}</div> : null}<div className="grid2" style={{ marginTop: 16 }}><div className="item"><div className="itemName">Suivi du traitement vidéo</div><div className="itemMeta">Road Damage — {progress.road.stage} : {progress.road.detail}</div><div className="itemMeta" style={{ marginTop: 6 }}>Street Signs — {progress.signs.stage} : {progress.signs.detail}</div></div><div className="item"><div className="itemName">Suivi du live</div><div className="itemMeta">{live ? "En cours" : "Arrêté"} · Road Damage : {counts.road} réponses · Street Signs : {counts.signs} réponses.</div><div className="itemMeta" style={{ marginTop: 6 }}>Les résultats apparaissent dans les pages Frames et les tableaux de bord correspondants.</div></div></div><div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 18 }}><Link className="pill" to="/road-damage/dashboard">أضرار الطرق</Link><Link className="pill" to="/street-signs/dashboard">إشارات المرور</Link></div></section></div>;
}
