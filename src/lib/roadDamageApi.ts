import { clearAuthSession, getAuthSession } from "./auth";

// Road damage has its own configurable service; do not inherit the street-sign URL.
const API_BASE = import.meta.env.VITE_ROAD_DAMAGE_API_URL?.trim() || import.meta.env.VITE_API_URL?.trim() || "http://localhost:8000";

export class ApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  formData?: FormData;
  token?: string;
  signal?: AbortSignal;
};

function getStoredToken(token?: string): string | undefined {
  return token ?? getAuthSession()?.accessToken ?? undefined;
}

function normalizeErrorMessage(value: unknown): string {
  if (typeof value === "string") {
    return value;
  }

  if (Array.isArray(value)) {
    return value.map((item) => normalizeErrorMessage(item)).filter(Boolean).join("\n");
  }

  if (value && typeof value === "object") {
    const message = (value as { message?: unknown; detail?: unknown }).message ?? (value as { detail?: unknown }).detail;
    if (typeof message === "string") {
      return message;
    }
    if (Array.isArray(message)) {
      return message.map((item) => normalizeErrorMessage(item)).filter(Boolean).join("\n");
    }
  }

  return "Something went wrong while talking to the road-damage backend.";
}

export function isApiAuthError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

export async function requestRoadDamageJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getStoredToken(options.token);

  if (options.body !== undefined && !options.formData) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.formData ?? (options.body !== undefined ? JSON.stringify(options.body) : undefined),
    signal: options.signal,
  });

  const text = await response.text();
  let payload: unknown = null;

  if (text) {
    try {
      payload = JSON.parse(text) as unknown;
    } catch {
      payload = text;
    }
  }

  if (!response.ok) {
    if (response.status === 401) {
      clearAuthSession();
    }
    throw new ApiError(normalizeErrorMessage(payload), response.status);
  }

  return payload as T;
}

export function getRoadDamageApiBaseUrl(): string {
  return API_BASE;
}

export function getRoadDamageToken(): string | undefined {
  return getStoredToken();
}

export function getCameraWsUrl(): string {
  const base = new URL(API_BASE);
  const protocol = base.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = new URL(`${protocol}//${base.host}`);
  wsUrl.pathname = "/api/camera/ws";

  return wsUrl.toString();
}

/** Browser WebSockets authenticate through Sec-WebSocket-Protocol, never a URL query string. */
export function openRoadDamageCameraSocket(token?: string): WebSocket {
  const effectiveToken = getStoredToken(token);
  return effectiveToken
    ? new WebSocket(getCameraWsUrl(), ["jwt", effectiveToken])
    : new WebSocket(getCameraWsUrl());
}

export type VideoItem = {
  id: string;
  filename: string;
  status: string;
  fps?: number;
  frame_count?: number;
  created_at?: string;
  user_id?: string;
  gpx_filename?: string;
};

export type VideoSummary = {
  total_video_frames: number;
  frames_saved: number;
  total_detections: number;
  detections_by_class: Record<string, number>;
};

export type FrameItem = {
  id: string;
  video_id?: string;
  session_id?: string;
  frame_number?: number;
  class_name?: string;
  confidence?: number;
  image_path?: string;
  gps?: { lat?: number; lng?: number; alt?: number | null; accuracy?: number | null; timestamp?: string };
  detections?: Array<Record<string, unknown>>;
  created_at?: string;
  user_id?: string;
  source_name?: string;
};

export function formatLiveSessionName(startedAt?: string) {
  const date = startedAt ? new Date(startedAt) : new Date();
  const value = Number.isNaN(date.getTime()) ? new Date() : date;
  return `LiveSession(${value.toLocaleString("fr-FR", { year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })})`;
}

export function formatFrameName(frame: Pick<FrameItem, "frame_number" | "video_id" | "session_id" | "source_name">) {
  const number = frame.frame_number ?? "—";
  const source = frame.source_name ?? frame.video_id ?? frame.session_id ?? "UnknownSource";
  return `Frame${number}From${source}`;
}

export function getFrameConfidence(frame: Pick<FrameItem, "confidence" | "detections"> & Record<string, unknown>): number | undefined {
  const toFraction = (value: unknown): number | undefined => {
    const numeric = typeof value === "number" ? value : typeof value === "string" ? Number(value) : Number.NaN;
    if (!Number.isFinite(numeric)) return undefined;
    // Some API responses return a fraction (0.87), others a percentage (87).
    return numeric > 1 ? numeric / 100 : numeric;
  };

  const read = (item: unknown): number | undefined => {
    if (!item || typeof item !== "object") return undefined;
    const values = item as Record<string, unknown>;
    for (const key of ["confidence", "confidence_score", "confidenceScore", "detection_confidence", "detectionConfidence", "confidence_pct", "score", "probability"]) {
      const confidence = toFraction(values[key]);
      if (confidence !== undefined) return confidence;
    }
    return undefined;
  };

  const direct = read(frame);
  if (direct !== undefined) return direct;

  for (const key of ["detections", "predictions", "results", "objects"]) {
    const candidates = (frame as Record<string, unknown>)[key];
    if (!Array.isArray(candidates)) continue;
    for (const candidate of candidates) {
      const confidence = read(candidate);
      if (confidence !== undefined) return confidence;
    }
  }

  return undefined;
}

export type DashboardStats = {
  total_videos?: number;
  total_frames?: number;
  total_detections?: number;
  detections_by_class?: Record<string, number>;
  recent_videos?: VideoItem[];
  active_sessions?: number;
  total_users?: number;
};

export type CameraSession = {
  id: string;
  session_id?: string;
  frame_count?: number;
  total_detections?: number;
  started_at?: string;
  ended_at?: string;
  gps_start?: { lat?: number; lng?: number };
  gps_end?: { lat?: number; lng?: number };
  status?: string;
  user_id?: string;
};

export type UserStat = {
  id?: string;
  user_id?: string;
  name?: string;
  email?: string;
  role?: string;
  videos_count?: number;
  frames_count?: number;
  sessions_count?: number;
  diagnoses_count?: number;
  active_sessions_count?: number;
  latest_activity_at?: string;
};

// Videos
export async function listVideos(skip = 0, limit = 20) {
  return requestRoadDamageJson<VideoItem[] | { items?: VideoItem[]; videos?: VideoItem[] }>(
    `/api/videos?skip=${skip}&limit=${limit}`,
  );
}

export async function getVideo(videoId: string) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/videos/${videoId}`);
}

export async function deleteVideo(videoId: string) {
  return requestRoadDamageJson(`/api/videos/${videoId}`, { method: "DELETE" });
}

export async function processVideo(videoId: string) {
  return requestRoadDamageJson(`/api/videos/${videoId}/process`, { method: "POST" });
}

export async function uploadVideo(file: File, gpxFile?: File | null) {
  const form = new FormData();
  form.append("file", file);
  if (gpxFile) {
    form.append("gpx_file", gpxFile);
  }

  return requestRoadDamageJson(`/api/videos/upload`, {
    method: "POST",
    formData: form,
  });
}

// Frames
export async function listFrames(params: {
  video_id?: string;
  session_id?: string;
  class_name?: string;
  min_confidence?: number;
  skip?: number;
  limit?: number;
} = {}) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  });

  const query = search.toString();
  return requestRoadDamageJson<FrameItem[] | { items?: FrameItem[]; frames?: FrameItem[] }>(
    `/api/frames${query ? `?${query}` : ""}`,
  );
}

export async function getFrame(frameId: string) {
  return requestRoadDamageJson<FrameItem>(`/api/frames/${frameId}`);
}

export type MapBounds = { min_lng: number; min_lat: number; max_lng: number; max_lat: number };
export type MapDetection = { id: string; module?: string; class_name?: string; confidence?: number; gps?: { lat?: number; lng?: number }; created_at?: string; needs_review?: boolean; repair_status?: string; [key: string]: unknown };
export function getRoadDamageMapDetections(params: MapBounds & { class_name?: string; repair_status?: string }, signal?: AbortSignal) {
  const query = new URLSearchParams(); Object.entries(params).forEach(([key, value]) => { if (value) query.set(key, String(value)); });
  return requestRoadDamageJson<MapDetection[] | { items?: MapDetection[] }>(`/api/detections/map?${query}`, { signal });
}
export const getRoadDamageDetection = (id: string) => requestRoadDamageJson<Record<string, unknown>>(`/api/detections/${id}`);
export const repairRoadDamageDetection = (id: string, body: Record<string, unknown>) => requestRoadDamageJson(`/api/detections/${id}/repair`, { method: "PATCH", body });

export async function getRoadDamageFrameImage(frameId: string, signal?: AbortSignal): Promise<string> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/api/frames/${frameId}/image`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    signal,
  });
  if (!response.ok) {
    if (response.status === 401) clearAuthSession();
    throw new ApiError("Unable to load the authenticated frame image.", response.status);
  }
  return URL.createObjectURL(await response.blob());
}

// Predict / summary
export async function getPredictionStatus(videoId: string) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/predict/status/${videoId}`);
}

export async function getPredictionSummary(videoId: string) {
  return requestRoadDamageJson<VideoSummary>(`/api/predict/${videoId}/summary`);
}

export async function waitForProcessing(videoId: string, onProgress?: (status: string) => void) {
  while (true) {
    const status = await getPredictionStatus(videoId);
    const currentStatus = String((status as { status?: unknown }).status ?? "");
    onProgress?.(currentStatus);
    if (currentStatus === "done" || currentStatus === "error") {
      return status;
    }
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
}

// Stats
export async function getDashboardStats() {
  return requestRoadDamageJson<DashboardStats>(`/api/stats/dashboard`);
}

export async function getDetectionsOverTime(days = 30) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/stats/detections-over-time?days=${days}`);
}

export async function getStatsByClass() {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/stats/by-class`);
}

export async function getDailyStats(days = 7) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/stats/daily?days=${days}`);
}

export async function getSessionsSummary() {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/stats/sessions`);
}

export async function listUsers() {
  return requestRoadDamageJson<UserStat[] | { users?: UserStat[] }>(`/api/stats/users`);
}

export async function getUserStats(userId: string) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/stats/users/${userId}`);
}

export async function getUserActivity(userId: string) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/stats/users/${userId}/activity`);
}

// Camera
export async function getCameraStatus() {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/camera/status`);
}

export async function listCameraSessions() {
  return requestRoadDamageJson<CameraSession[] | { sessions?: CameraSession[]; data?: CameraSession[] }>(
    `/api/camera/sessions`,
  );
}

export async function getCameraSession(sessionId: string) {
  return requestRoadDamageJson<Record<string, unknown>>(`/api/camera/sessions/${sessionId}`);
}

export async function getCameraSessionFrames(sessionId: string, skip = 0, limit = 100) {
  return requestRoadDamageJson<FrameItem[] | { frames?: FrameItem[]; data?: FrameItem[] }>(
    `/api/camera/sessions/${sessionId}/frames?skip=${skip}&limit=${limit}`,
  );
}
