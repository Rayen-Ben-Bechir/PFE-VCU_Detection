# Road Damage Detection API

A FastAPI backend for detecting road damage (potholes, cracks, manholes) using YOLO object detection. Supports video upload processing, live camera feeds via WebSocket, GPS tagging, and comprehensive statistics.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Prerequisites](#prerequisites)
- [Setup & Installation](#setup--installation)
- [Running the Server](#running-the-server)
- [API Endpoints](#api-endpoints)
  - [Videos](#1-videos)
  - [Frames](#2-frames)
  - [Diagnosis](#3-diagnosis)
  - [Predict / Processing](#4-predict--processing)
  - [Statistics / Dashboard](#5-statistics--dashboard)
  - [Camera / Live Feed](#6-camera--live-feed)
  - [Root](#7-root)
- [WebSocket Protocol (Live Camera)](#websocket-protocol-live-camera)
- [Data Models](#data-models)
- [Configuration](#configuration)
- [Frontend Integration Guide](#frontend-integration-guide)
- [Troubleshooting](#troubleshooting)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    React Frontend                            │
│  (Video upload, dashboard, live camera, frame gallery)       │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP / WebSocket
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI Backend (port 8000)                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐   │
│  │  Videos  │ │  Frames  │ │  Stats   │ │  Camera/WS   │   │
│  │  Routes  │ │  Routes  │ │  Routes  │ │  Routes      │   │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────┬───────┘   │
│       │            │            │               │           │
│  ┌────▼────────────▼────────────▼───────────────▼───────┐   │
│  │              Services Layer                           │   │
│  │  Predictor (YOLO) │ Filter │ GPS │ Storage           │   │
│  └────────────────────────┬─────────────────────────────┘   │
│                           │                                  │
│  ┌────────────────────────▼─────────────────────────────┐   │
│  │              MongoDB (road_damage DB)                  │   │
│  │  Collections: videos, frames, live_sessions           │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Detection Classes

| Class ID | Name     |
|----------|----------|
| 0        | Pothole  |
| 1        | Crack    |
| 2        | Manhole  |

---

## Prerequisites

| Requirement | Version / Notes |
|-------------|----------------|
| Python      | 3.10+ |
| MongoDB     | 6.0+ (running on `localhost:27017`) |
| Node.js     | 18+ (for React frontend) |
| YOLO Model  | Pre-trained `.pt` file at `runs/detect/road_damage_v1/weights/best.pt` |

---

## Setup & Installation

### 1. Clone & navigate

```bash
cd road-damage-yolo
```

### 2. Create & activate virtual environment

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install fastapi uvicorn[standard] pymongo opencv-python numpy ultralytics
```

Optional — for GPS location via Windows Location API:

```bash
pip install winsdk
```

Optional — for IP geolocation fallback:

```bash
pip install requests
```

### 4. Start MongoDB

Make sure MongoDB is running locally on port 27017.

### 5. Verify YOLO model

Ensure the model file exists at:
```
runs/detect/road_damage_v1/weights/best.pt
```

---

## Running the Server

```bash
# From the project root directory
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

The server will:
1. Load the YOLO model into memory
2. Ping MongoDB to verify the connection
3. Print confirmation messages
4. Start listening on `http://localhost:8000`

**Swagger docs:** `http://localhost:8000/docs`
**ReDoc:** `http://localhost:8000/redoc`

---

## API Endpoints

### 1. Videos

#### `POST /api/videos/upload`
Upload a video file for YOLO processing.

- **Content-Type:** `multipart/form-data`
- **Body:** `file` (File) — the video file (.mp4, .avi, .mov, etc.)
- **Response (201):**
```json
{
  "id": "6a61d7575ff07261f2222b76",
  "filename": "road_scan.mp4",
  "filepath": "C:\\...\\uploads\\road_scan.mp4",
  "status": "uploaded",
  "fps": 30.0,
  "frame_count": 450,
  "gps": { "lat": 36.899, "lng": 10.189, "alt": null, "accuracy": null, "timestamp": "2026-07-23T10:00:00Z" },
  "created_at": "2026-07-23T10:00:00Z"
}
```

#### `GET /api/videos`
List all uploaded videos (newest first).

| Query Param | Type   | Default | Description |
|-------------|--------|---------|-------------|
| `skip`      | int    | 0       | Pagination offset |
| `limit`     | int    | 20      | Max items to return |

- **Response:** Array of `VideoListItem`

#### `GET /api/videos/{video_id}`
Get details of a single video.

- **Response:** `VideoOut`

#### `DELETE /api/videos/{video_id}`
Delete a video and all its associated frames (from disk and database).

- **Response:**
```json
{ "message": "Video deleted successfully" }
```

#### `POST /api/videos/{video_id}/process`
Start YOLO processing on an uploaded video (runs asynchronously in background).

- **Response:**
```json
{ "message": "Processing started", "video_id": "6a61d7575ff07261f2222b76" }
```

**Processing pipeline:**
1. Reads video frame-by-frame (processes every 25th frame by default)
2. Runs YOLO inference on each frame
3. Filters frames by road area (keeps only frames with 1–3 valid detections in the lower portion of the image)
4. Saves filtered frame images to `runs/detect/frames_db/{video_id}/`
5. Stores frame metadata + detections + GPS in MongoDB
6. Updates video status to `"done"` (or `"error"` on failure)

**Video status lifecycle:** `uploaded` → `processing` → `done` / `error`

---

### 2. Frames

#### `GET /api/frames`
List frames with optional filters and pagination.

| Query Param      | Type   | Default | Description |
|------------------|--------|---------|-------------|
| `video_id`       | string | —       | Filter by video ID |
| `class_name`     | string | —       | Filter by detection class (e.g., "pothole") |
| `min_confidence` | float  | 0.0     | Minimum confidence threshold |
| `skip`           | int    | 0       | Pagination offset |
| `limit`          | int    | 50      | Max items (max 200) |

- **Response:** Array of `FrameListItem`
```json
[
  {
    "id": "6a61d...",
    "video_id": "6a61d7575ff07261f2222b76",
    "frame_number": 25,
    "image_path": "C:\\...\\frames_db\\6a61d...\\frame_000025.jpg",
    "gps": { "lat": 36.899, "lng": 10.189, ... },
    "detection_count": 2,
    "classes_found": ["pothole", "crack"],
    "confidence": 0.92,
    "created_at": "2026-07-23T10:00:00Z"
  }
]
```

#### `GET /api/frames/{frame_id}`
Get full details of a single frame including all detections.

- **Response:** `FrameOut` (includes full `detections` array with bounding boxes)

#### `GET /api/frames/{frame_id}/image`
Serve the saved frame image as JPEG.

- **Authentication:** `Authorization: Bearer <accessToken>` is required. Do
  not put an access token in the URL. Browser clients must fetch the image
  with this header and render a Blob URL; an `<img src="...">` request cannot
  attach an Authorization header itself.
- **Response:** Binary JPEG image (`Content-Type: image/jpeg`)

---

### 3. Diagnosis

#### `GET /api/frames/{frame_id}/diagnosis`
Get the cached Gemini diagnosis for a frame.

- **Response:** `DiagnosisOut`

#### `POST /api/frames/{frame_id}/diagnosis`
Generate or refresh a diagnosis using Gemini.

| Query Param | Type   | Default | Description |
|-------------|--------|---------|-------------|
| `force_refresh` | bool | false | Ignore the cache and recompute the diagnosis |
| `currency` | string | `TND` | Currency for the cost estimate |
| `region_hint` | string | `Tunisia` | Optional local pricing hint such as a country or city |

- **Response:** `DiagnosisOut`

---

### 4. Predict / Processing

#### `GET /api/predict/status/{video_id}`
Get the current processing status of a video.

- **Response:** `VideoOut` (check the `status` field)

#### `GET /api/predict/{video_id}/summary`
Get a summary of predictions for a processed video.

- **Response:**
```json
{
  "video_id": "6a61d7575ff07261f2222b76",
  "filename": "road_scan.mp4",
  "status": "done",
  "fps": 30.0,
  "total_video_frames": 450,
  "frames_saved": 12,
  "total_detections": 18,
  "detections_by_class": {
    "pothole": 10,
    "crack": 5,
    "manhole": 3
  }
}
```

---

### 5. Statistics / Dashboard

#### `GET /api/stats/dashboard`
Aggregated dashboard statistics.

- **Response:**
```json
{
  "total_videos": 5,
  "total_frames": 120,
  "total_detections": 180,
  "detections_by_class": { "pothole": 100, "crack": 50, "manhole": 30 },
  "recent_videos": [ ... ]  // Array of VideoListItem (last 5)
}
```

#### `GET /api/stats/detections-over-time`
Detection counts grouped by day for trend charts.

| Query Param | Type | Default | Description |
|-------------|------|---------|-------------|
| `days`      | int  | 30      | Lookback period (1–365) |

- **Response:**
```json
{
  "days": 30,
  "trend": {
    "2026-07-01": { "pothole": 5, "crack": 2, "manhole": 0 },
    "2026-07-02": { "pothole": 3, "crack": 1, "manhole": 1 }
  }
}
```

#### `GET /api/stats/by-class`
Total detection counts grouped by damage class with confidence stats.

- **Response:**
```json
{
  "classes": [
    { "class_id": 0, "class_name": "pothole", "count": 100, "avg_confidence": 0.87, "max_confidence": 0.99 },
    { "class_id": 1, "class_name": "crack", "count": 50, "avg_confidence": 0.72, "max_confidence": 0.95 },
    { "class_id": 2, "class_name": "manhole", "count": 30, "avg_confidence": 0.91, "max_confidence": 0.98 }
  ]
}
```

#### `GET /api/stats/daily`
Per-day summary: frames captured, detections found, unique classes seen.

| Query Param | Type | Default | Description |
|-------------|------|---------|-------------|
| `days`      | int  | 7       | Lookback period (1–90) |

- **Response:**
```json
{
  "daily": [
    { "date": "2026-07-23", "frames": 15, "detections": 22, "unique_classes": ["crack", "pothole"] }
  ]
}
```

#### `GET /api/stats/sessions`
Summary of all live camera sessions.

- **Response:**
```json
{
  "total_sessions": 3,
  "active_sessions": 0,
  "total_frames_captured": 450,
  "total_detections": 67,
  "avg_frames_per_session": 150.0
}
```

---

### 6. Camera / Live Feed

#### `GET /api/camera/status`
Return currently active camera sessions.

- **Response:**
```json
{
  "active_sessions_count": 1,
  "active_sessions": [
    { "session_id": "6a61d...", "start_time": "2026-07-23T10:00:00", "frame_count": 45, "detection_count": 12 }
  ]
}
```

#### `GET /api/camera/sessions`
List all historical camera sessions (latest first, max 50).

- **Response:** Array of `LiveSessionOut`

#### `GET /api/camera/sessions/{session_id}`
Get details for a single camera session.

- **Response:** `LiveSessionOut`

#### `GET /api/camera/sessions/{session_id}/frames`
Get saved frames for a specific camera session.

| Query Param | Type | Default | Description |
|-------------|------|---------|-------------|
| `skip`      | int  | 0       | Pagination offset |
| `limit`     | int  | 100     | Max items to return |

- **Response:** Array of frame documents

#### `WebSocket /api/camera/ws`
Real-time camera feed WebSocket. See [WebSocket Protocol](#websocket-protocol-live-camera) below.

---

### 7. Root

#### `GET /`
API information.

- **Response:**
```json
{
  "app": "Road Damage Detection API",
  "version": "1.0.0",
  "docs": "/docs"
}
```

---

## WebSocket Protocol (Live Camera)

### Connection

```javascript
const ws = new WebSocket("ws://localhost:8000/api/camera/ws");
```

### Sending Frames (Client → Server)

Send raw JPEG bytes as binary:

```javascript
// Capture from <video> element via Canvas
const canvas = document.createElement("canvas");
canvas.width = video.videoWidth;
canvas.height = video.videoHeight;
canvas.getContext("2d").drawImage(video, 0, 0);
canvas.toBlob((blob) => {
  ws.send(blob);  // Binary JPEG bytes
}, "image/jpeg", 80);
```

Or send as base64 JSON:

```javascript
ws.send(JSON.stringify({
  image: "base64-encoded-jpeg-data..."
}));
```

### Receiving Results (Server → Client)

**When a frame is saved (detections found in road area):**

```json
{
  "type": "result",
  "session_id": "6a61d7575ff07261f2222b76",
  "frame_number": 12,
  "num_detections": 2,
  "detections": [
    { "class_id": 0, "class_name": "pothole", "confidence": 0.92, "x1": 100.5, "y1": 200.3, "x2": 150.7, "y2": 250.1 },
    { "class_id": 1, "class_name": "crack", "confidence": 0.78, "x1": 300.2, "y1": 400.6, "x2": 350.4, "y2": 450.8 }
  ],
  "saved": true,
  "image_path": "C:\\...\\frames_db\\6a61d...\\frame_000012.jpg",
  "gps": { "lat": 36.899, "lng": 10.189, "alt": null, "accuracy": null, "timestamp": "2026-07-23T10:00:00Z" }
}
```

**When a frame is skipped (no valid road detections):**

```json
{
  "type": "update",
  "session_id": "6a61d7575ff07261f2222b76",
  "frame_number": 13,
  "detections": [ ... ],
  "valid_detections": 0,
  "saved": false,
  "reason": "does not meet filter criteria"
}
```

**On error:**

```json
{
  "error": "Inference error: ..."
}
```

### Stopping a Session

Send a stop command:

```javascript
ws.send(JSON.stringify({ command: "stop" }));
```

The server will close the session gracefully.

### Frame Rate

The server enforces a minimum interval of **0.2 seconds** between processed frames (~5 FPS max) to avoid CPU overload. Frames sent faster than this are silently dropped.

---

## Data Models

### `VideoOut`
| Field          | Type    | Description |
|----------------|---------|-------------|
| `id`           | string  | MongoDB ObjectId |
| `filename`     | string  | Original filename |
| `filepath`     | string  | Full path on disk |
| `status`       | string  | `uploaded` / `processing` / `done` / `error` |
| `fps`          | float?  | Video FPS |
| `frame_count`  | int?    | Total frames in video |
| `gps`          | GPSData?| GPS location at upload time |
| `error_message`| string? | Error details if status is `error` |
| `created_at`   | datetime| Upload timestamp |

### `VideoListItem`
Same as `VideoOut` but without `filepath` and `error_message`.

### `FrameOut`
| Field          | Type            | Description |
|----------------|-----------------|-------------|
| `id`           | string          | MongoDB ObjectId |
| `video_id`     | string          | Parent video ID |
| `frame_number` | int             | Frame index in video |
| `image_path`   | string          | Full path to saved JPEG |
| `gps`          | GPSData?        | GPS location |
| `detections`   | list[Detection] | All detections in this frame |
| `created_at`   | datetime        | Timestamp |

### `FrameListItem`
Lightweight version of `FrameOut` with `detection_count`, `classes_found`, and `confidence` instead of the full detections array. `confidence` is the highest detection confidence in the frame.

### `Detection`
| Field       | Type   | Description |
|-------------|--------|-------------|
| `class_id`  | int    | 0=pothole, 1=crack, 2=manhole |
| `class_name`| string | Human-readable class name |
| `confidence`| float  | 0.0–1.0 |
| `x1`, `y1`  | float  | Top-left corner (absolute pixels) |
| `x2`, `y2`  | float  | Bottom-right corner (absolute pixels) |

### `GPSData`
| Field      | Type      | Description |
|------------|-----------|-------------|
| `lat`      | float     | Latitude |
| `lng`      | float     | Longitude |
| `alt`      | float?    | Altitude (meters) |
| `accuracy` | float?    | Accuracy (meters) |
| `timestamp`| datetime? | GPS timestamp |

### `LiveSessionOut`
| Field                 | Type            | Description |
|-----------------------|-----------------|-------------|
| `id`                  | string          | MongoDB ObjectId |
| `started_at`          | datetime        | Session start time |
| `ended_at`            | datetime?       | Session end time |
| `total_frames_captured`| int            | Frames saved |
| `total_detections`    | int             | Total detections |
| `gps_track`           | list[GPSData]   | GPS trail |
| `active`              | bool            | Whether session is still running |

### `DashboardStats`
| Field                | Type                      | Description |
|----------------------|---------------------------|-------------|
| `total_videos`       | int                       | Total uploaded videos |
| `total_frames`       | int                       | Total saved frames |
| `total_detections`   | int                       | Total detections across all frames |
| `detections_by_class`| dict[string, int]         | Per-class counts |
| `recent_videos`      | list[VideoListItem]       | Last 5 videos |

---

## Configuration

All configuration is in `backend/config.py`:

| Setting               | Default                          | Description |
|-----------------------|----------------------------------|-------------|
| `MODEL_PATH`          | `runs/detect/road_damage_v1/weights/best.pt` | YOLO weights file |
| `CONFIDENCE_THRESHOLD`| 0.25                             | Minimum confidence for detections |
| `IMAGE_SIZE`          | 640                              | YOLO input size |
| `DEVICE`              | `"cpu"`                          | Inference device (`"cpu"` or `"cuda:0"`) |
| `VID_STRIDE`          | 25                               | Process every Nth frame for video uploads |
| `ROAD_THRESHOLD`      | 0.6                              | Keep lower 40% of image (road area) |
| `SIDE_MARGIN`         | 0.1                              | Avoid far left/right edges |
| `TOP_MARGIN`          | 0.15                             | Avoid sky/trees |
| `MAX_VALID_DETECTIONS`| 3                                | Max valid detections to keep a frame |
| `MONGO_URI`           | `mongodb://localhost:27017`       | MongoDB connection string |
| `MONGO_DB_NAME`       | `road_damage`                    | Database name |
| `GEMINI_API_KEY`      | unset                             | Gemini API key for diagnosis |
| `GEMINI_MODEL`        | `gemini-3.6-flash`                | Gemini model used for diagnosis |
| `DIAGNOSIS_PROMPT_VERSION` | `v1`                        | Prompt version used for cache invalidation |
| `DIAGNOSIS_CACHE_TTL_HOURS` | `168`                     | Cache lifetime for frame diagnoses |
| `DIAGNOSIS_DEFAULT_CURRENCY` | `TND`                   | Default currency for estimates |
| `DIAGNOSIS_DEFAULT_REGION_HINT` | `Tunisia`            | Default region hint for pricing |
| `HOST`                | `0.0.0.0`                        | Server bind address |
| `PORT`                | 8000                             | Server port |

---

## Frontend Integration Guide

### Recommended Pages / Views

| Page | Endpoints to Use | Description |
|------|-----------------|-------------|
| **Dashboard** | `GET /api/stats/dashboard`, `GET /api/stats/detections-over-time`, `GET /api/stats/by-class`, `GET /api/stats/daily` | Overview cards, trend charts, class breakdown |
| **Video Upload** | `POST /api/videos/upload`, `GET /api/videos` | Upload form + video list |
| **Video Detail** | `GET /api/videos/{id}`, `POST /api/videos/{id}/process`, `GET /api/predict/{id}/summary` | Video info, trigger processing, view results |
| **Frame Gallery** | `GET /api/frames?video_id={id}`, `GET /api/frames/{id}/image`, `POST /api/frames/{id}/diagnosis` | Grid of saved frames with detection overlays and repair estimates |
| **Live Camera** | WebSocket `ws://localhost:8000/api/camera/ws`, `GET /api/camera/sessions` | Real-time camera feed + session history |
| **Stats Explorer** | `GET /api/stats/by-class`, `GET /api/stats/daily`, `GET /api/stats/detections-over-time` | Detailed statistics and charts |

### React Integration Example

```typescript
// api.ts — API client example
const API_BASE = "http://localhost:8000";

// ── Videos ──────────────────────────────────────────────
export async function uploadVideo(file: File) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/videos/upload`, {
    method: "POST",
    body: form,
  });
  return res.json();
}

export async function listVideos(skip = 0, limit = 20) {
  const res = await fetch(`${API_BASE}/api/videos?skip=${skip}&limit=${limit}`);
  return res.json();
}

export async function getVideo(videoId: string) {
  const res = await fetch(`${API_BASE}/api/videos/${videoId}`);
  return res.json();
}

export async function deleteVideo(videoId: string) {
  const res = await fetch(`${API_BASE}/api/videos/${videoId}`, {
    method: "DELETE",
  });
  return res.json();
}

export async function processVideo(videoId: string) {
  const res = await fetch(`${API_BASE}/api/videos/${videoId}/process`, {
    method: "POST",
  });
  return res.json();
}

// ── Frames ──────────────────────────────────────────────
export async function listFrames(params: {
  video_id?: string;
  class_name?: string;
  min_confidence?: number;
  skip?: number;
  limit?: number;
}) {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v !== undefined).map(([k, v]) => [k, String(v)])
  ).toString();
  const res = await fetch(`${API_BASE}/api/frames?${qs}`);
  return res.json();
}

export async function getFrameImageUrl(frameId: string, accessToken: string) {
  const response = await fetch(`${API_BASE}/api/frames/${frameId}/image`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  if (!response.ok) throw new Error("Unable to load frame image");
  return URL.createObjectURL(await response.blob());
}

// ── Predict / Summary ───────────────────────────────────
export async function getPredictionStatus(videoId: string) {
  const res = await fetch(`${API_BASE}/api/predict/status/${videoId}`);
  return res.json();
}

export async function getPredictionSummary(videoId: string) {
  const res = await fetch(`${API_BASE}/api/predict/${videoId}/summary`);
  return res.json();
}

// ── Stats / Dashboard ───────────────────────────────────
export async function getDashboardStats() {
  const res = await fetch(`${API_BASE}/api/stats/dashboard`);
  return res.json();
}

export async function getDetectionsOverTime(days = 30) {
  const res = await fetch(`${API_BASE}/api/stats/detections-over-time?days=${days}`);
  return res.json();
}

export async function getStatsByClass() {
  const res = await fetch(`${API_BASE}/api/stats/by-class`);
  return res.json();
}

export async function getDailyStats(days = 7) {
  const res = await fetch(`${API_BASE}/api/stats/daily?days=${days}`);
  return res.json();
}

export async function getSessionsSummary() {
  const res = await fetch(`${API_BASE}/api/stats/sessions`);
  return res.json();
}

// ── Camera / Live Sessions ──────────────────────────────
export async function getCameraStatus() {
  const res = await fetch(`${API_BASE}/api/camera/status`);
  return res.json();
}

export async function listCameraSessions() {
  const res = await fetch(`${API_BASE}/api/camera/sessions`);
  return res.json();
}

export async function getCameraSession(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/camera/sessions/${sessionId}`);
  return res.json();
}

export async function getCameraSessionFrames(sessionId: string, skip = 0, limit = 100) {
  const res = await fetch(`${API_BASE}/api/camera/sessions/${sessionId}/frames?skip=${skip}&limit=${limit}`);
  return res.json();
}
```

### WebSocket React Hook Example

```typescript
import { useEffect, useRef, useState } from "react";

interface WSResult {
  type: "result" | "update";
  session_id: string;
  frame_number: number;
  detections?: Detection[];
  saved: boolean;
  image_path?: string;
  gps?: GPSData;
  reason?: string;
  error?: string;
}

export function useCameraWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [results, setResults] = useState<WSResult[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    const ws = new WebSocket("ws://localhost:8000/api/camera/ws");
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.session_id && !sessionId) setSessionId(data.session_id);
      setResults((prev) => [...prev.slice(-100), data]);
    };

    return () => ws.close();
  }, []);

  const sendFrame = (blob: Blob) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(blob);
    }
  };

  const stop = () => {
    wsRef.current?.send(JSON.stringify({ command: "stop" }));
  };

  return { connected, results, sessionId, sendFrame, stop };
}
```

### Displaying Frame Images

```tsx
// FrameImage.tsx
function FrameImage({ frameId, accessToken }: { frameId: string; accessToken: string }) {
  const [url, setUrl] = useState<string>();
  useEffect(() => {
    let currentUrl: string | undefined;
    getFrameImageUrl(frameId, accessToken).then((value) => {
      currentUrl = value;
      setUrl(value);
    });
    return () => { if (currentUrl) URL.revokeObjectURL(currentUrl); };
  }, [frameId, accessToken]);
  return (
    <img
      src={url}
      alt={`Frame ${frameId}`}
      style={{ maxWidth: "100%" }}
    />
  );
}
```

### Polling for Processing Status

```typescript
// After calling POST /api/videos/{id}/process, poll until done:
async function waitForProcessing(videoId: string, onProgress?: (status: string) => void) {
  while (true) {
    const status = await getPredictionStatus(videoId);
    onProgress?.(status.status);
    if (status.status === "done" || status.status === "error") {
      return status;
    }
    await new Promise((r) => setTimeout(r, 2000)); // poll every 2s
  }
}
```

---

## Troubleshooting

| Problem | Likely Cause | Solution |
|---------|-------------|----------|
| `ModuleNotFoundError: No module named 'pymongo'` | Missing dependencies | `pip install pymongo` |
| `ServerError: connection refused` on startup | MongoDB not running | Start MongoDB service |
| `FileNotFoundError: Model not found` | Wrong model path | Check `MODEL_PATH` in `config.py` |
| `422 Unprocessable Entity` on upload | Wrong Postman body format | Use `form-data` with key=`file`, type=File |
| `500 Internal Server Error` on any endpoint | ObjectId serialization | Ensure server is running the latest code (restart) |
| WebSocket disconnects immediately | Firewall or proxy issue | Check network, try `ws://127.0.0.1:8000/api/camera/ws` |
| No detections on video | Confidence too high or stride too large | Lower `CONFIDENCE_THRESHOLD` or `VID_STRIDE` in `config.py` |
| GPS always (0,0) | No GPS hardware or IP fallback | Install `winsdk` or `requests`, or mock GPS data |

---

## Project Structure

```
road-damage-yolo/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py             # Central configuration
│   ├── database.py           # MongoDB connection & collections
│   ├── models.py             # Pydantic schemas
│   ├── routes/
│   │   ├── videos.py         # Video upload/delete/process
│   │   ├── frames.py         # Frame listing & image serving
│   │   ├── predict.py        # Prediction status & summary
│   │   ├── stats.py          # Dashboard & statistics
│   │   └── camera.py         # WebSocket & session management
│   └── services/
│       ├── predictor.py      # YOLO inference
│       ├── filter.py         # Frame filtering by road area
│       ├── gps.py            # GPS location (WinSDK + IP fallback)
│       └── storage.py        # File save/delete helpers
├── runs/detect/road_damage_v1/weights/
│   └── best.pt               # Trained YOLO model
├── uploads/                  # Uploaded video files
├── requirements.txt
├── data.yaml                 # Dataset config
└── README.md
```
