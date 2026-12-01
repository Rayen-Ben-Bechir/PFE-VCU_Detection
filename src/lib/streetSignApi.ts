import { clearAuthSession, getAuthSession } from "./auth";

const API_BASE = import.meta.env.VITE_DETECTION_API_URL?.trim() || "http://localhost:8000";

export class StreetSignApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "StreetSignApiError";
    this.status = status;
  }
}

type RequestOptions = { method?: string; body?: unknown; formData?: FormData; signal?: AbortSignal };
export type Gps = { latitude?: number; longitude?: number; lat?: number; lng?: number; alt?: number | null; accuracy?: number | null; timestamp?: string };
export type StreetSignFrame = {
  frame_id: string; video_id?: string; session_id?: string; frame_number?: number;
  detection_count?: number; classes_found?: string[]; gps?: Gps;
  detections?: Array<{ class_name?: string; confidence?: number; [key: string]: unknown }>;
  created_at?: string;
  id?: string; _id?: string;
};
export type StreetSignVideo = { video_id: string; filename?: string; status: "uploaded" | "processing" | "done" | "error" | string; created_at?: string; fps?: number; frame_count?: number };
export type Diagnosis = { frame_id: string; status: string; sign_type?: string; condition?: "good" | "damaged" | string; condition_percentages?: Record<string, number>; needs_human_repair?: boolean; confidence?: number; disclaimer?: string; model_name?: string; cached?: boolean; created_at?: string; signs?: Array<{ sign_type: string; condition: string; confidence: number; condition_percentages?: Record<string, number> }> };

export function formatStreetSignLiveSessionName(startedAt?: string) {
  const timestamp = startedAt
    ? new Date(startedAt).toLocaleString("en-US", { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })
    : "Unknown time";
  return `LiveSession(${timestamp})`;
}

export function formatStreetSignFrameName(frame: StreetSignFrame, options: { videoName?: string; sessionStartedAt?: string } = {}) {
  const source = frame.session_id
    ? formatStreetSignLiveSessionName(options.sessionStartedAt ?? frame.created_at)
    : options.videoName ?? frame.video_id ?? "Video";
  return `Frame(${frame.frame_number ?? "—"})From${source}`;
}

export function getStreetSignFrameConfidence(frame: StreetSignFrame): number | undefined {
  const candidates = [
    (frame as Record<string, unknown>).confidence,
    ...(frame.detections ?? []).flatMap((detection) => [detection.confidence, detection.confidence_score, detection.score]),
  ];
  for (const candidate of candidates) {
    const value = typeof candidate === "number" ? candidate : typeof candidate === "string" ? Number(candidate) : Number.NaN;
    if (Number.isFinite(value)) return value > 1 ? value / 100 : value;
  }
  return undefined;
}

export function getStreetSignFrameClassNames(frame: StreetSignFrame): string[] {
  const direct = frame.classes_found?.filter((name): name is string => typeof name === "string" && Boolean(name.trim())) ?? [];
  const detected = (frame.detections ?? []).map((detection) => detection.class_name).filter((name): name is string => typeof name === "string" && Boolean(name.trim()));
  return [...new Set([...direct, ...detected])];
}

export function getStreetSignDetectionCount(frame: StreetSignFrame): number {
  return frame.detection_count ?? frame.detections?.length ?? 0;
}

function message(payload: unknown) {
  if (typeof payload === "string") return payload;
  if (payload && typeof payload === "object") {
    const value = (payload as { detail?: unknown; message?: unknown }).detail ?? (payload as { message?: unknown }).message;
    if (typeof value === "string") return value;
    if (Array.isArray(value)) return value.join("\n");
  }
  return "The street-sign service request failed.";
}

export async function streetSignRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const token = getAuthSession()?.accessToken;
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined && !options.formData) headers["Content-Type"] = "application/json";
  const response = await fetch(`${API_BASE}${path}`, { method: options.method ?? "GET", headers, body: options.formData ?? (options.body === undefined ? undefined : JSON.stringify(options.body)), signal: options.signal });
  const text = await response.text();
  let payload: unknown = null;
  try { payload = text ? JSON.parse(text) : null; } catch { payload = text; }
  if (!response.ok) {
    if (response.status === 401) {
      clearAuthSession();
      window.location.assign("/login");
    }
    throw new StreetSignApiError(message(payload), response.status);
  }
  return payload as T;
}

export const listStreetSignVideos = () => streetSignRequest<StreetSignVideo[] | { items?: StreetSignVideo[]; videos?: StreetSignVideo[] }>("/api/videos");
export const getStreetSignVideo = (id: string) => streetSignRequest<StreetSignVideo>(`/api/videos/${id}`);
export const deleteStreetSignVideo = (id: string) => streetSignRequest<void>(`/api/videos/${id}`, { method: "DELETE" });
export async function uploadStreetSignVideo(file: File) { const form = new FormData(); form.append("file", file); return streetSignRequest<{ video_id: string }>("/api/videos/upload", { method: "POST", formData: form }); }
export async function uploadStreetSignGpx(videoId: string, file: File) { const form = new FormData(); form.append("file", file); return streetSignRequest(`/api/videos/${videoId}/gpx`, { method: "POST", formData: form }); }
export const processStreetSignVideo = (id: string) => streetSignRequest(`/api/videos/${id}/process`, { method: "POST" });
export const getStreetSignStatus = (id: string) => streetSignRequest<{ status: string }>(`/api/predict/status/${id}`);
export function listStreetSignFrames(params: { video_id?: string; session_id?: string; limit?: number } = {}) {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => { if (value !== undefined) q.set(key, String(value)); });
  return streetSignRequest<StreetSignFrame[] | { items?: StreetSignFrame[]; frames?: StreetSignFrame[]; data?: unknown; results?: unknown }>(`/api/frames${q.size ? `?${q}` : ""}`);
}
export type StreetSignMapDetection = { id: string; module?: string; class_name?: string; sign_type?: string; condition?: string; confidence?: number; gps?: { lat?: number; lng?: number }; created_at?: string; needs_review?: boolean; needs_human_repair?: boolean; repair_status?: string; [key: string]: unknown };
export function getStreetSignMapDetections(params: { min_lng: number; min_lat: number; max_lng: number; max_lat: number; class_name?: string; condition?: string; repair_status?: string }, signal?: AbortSignal) { const query = new URLSearchParams(); Object.entries(params).forEach(([key, value]) => { if (value) query.set(key, String(value)); }); return streetSignRequest<StreetSignMapDetection[] | { items?: StreetSignMapDetection[] }>(`/api/detections/map?${query}`, { signal }); }
export const getStreetSignDetection = (id: string) => streetSignRequest<Record<string, unknown>>(`/api/detections/${id}`);
export const repairStreetSignDetection = (id: string, body: Record<string, unknown>) => streetSignRequest(`/api/detections/${id}/repair`, { method: "PATCH", body });
export const getStreetSignFrame = (id: string) => streetSignRequest<StreetSignFrame>(`/api/frames/${id}`);
export const diagnoseStreetSignFrame = (id: string) => streetSignRequest<Diagnosis>(`/api/frames/${id}/diagnosis`, { method: "POST" });
export const getStreetSignDashboard = () => streetSignRequest<{ videos: number; frames: number; detections: number; classes: Record<string, number> }>("/api/stats/dashboard");
export const getStreetSignStatsByClass = () => streetSignRequest<Record<string, unknown> | Array<Record<string, unknown>>>("/api/stats/by-class");
export const getStreetSignDailyStats = (days = 7) => streetSignRequest<Record<string, unknown> | Array<Record<string, unknown>>>(`/api/stats/daily?days=${days}`);
export const getStreetSignSessionsSummary = () => streetSignRequest<Record<string, unknown> | Array<Record<string, unknown>>>("/api/stats/sessions");
export const listStreetSignUsers = () => streetSignRequest<Array<Record<string, unknown>> | { users?: Array<Record<string, unknown>> }>("/api/stats/users");
export const listStreetSignSessions = () => streetSignRequest<Array<Record<string, unknown>> | { sessions?: Array<Record<string, unknown>> }>("/api/camera/sessions");
export const getStreetSignSessionFrames = (id: string) => streetSignRequest<StreetSignFrame[] | { frames?: StreetSignFrame[] }>(`/api/camera/sessions/${id}/frames`);
export const stopStreetSignSession = (id: string) => streetSignRequest(`/api/camera/sessions/${id}/stop`, { method: "POST" });
export function getStreetSignWsUrl() { const base = new URL(API_BASE); return `${base.protocol === "https:" ? "wss" : "ws"}://${base.host}/api/camera/ws`; }
export function openStreetSignCameraSocket(): WebSocket { const token = getAuthSession()?.accessToken; return token ? new WebSocket(getStreetSignWsUrl(), ["jwt", token]) : new WebSocket(getStreetSignWsUrl()); }
export async function getStreetSignFrameImage(id: string): Promise<string> { const token = getAuthSession()?.accessToken; const response = await fetch(`${API_BASE}/api/frames/${id}/image`, { headers: token ? { Authorization: `Bearer ${token}` } : {} }); if (!response.ok) throw new StreetSignApiError("Unable to load the annotated frame.", response.status); return URL.createObjectURL(await response.blob()); }
