# Camera Live Feed — WebSocket Integration Guide

## Overview

The backend exposes a **WebSocket endpoint** for real-time camera frame processing. The client sends live frames from the device camera, and the server runs YOLO inference, filters detections, saves annotated frames + labels, and returns results — all in real time.

---

## WebSocket Endpoint

```
ws://localhost:8000/api/camera/ws
```

### Connection

1. Open a WebSocket connection to the URL above.
2. The server automatically creates a new **session** (stored in MongoDB).
3. Start sending frames immediately.

### Sending Frames (Client → Server)

**Option A — Binary (RECOMMENDED, lower overhead):**

Send raw JPEG bytes as a **binary WebSocket message**.

```typescript
// React example — capture webcam frame and send as binary
const canvas = document.createElement('canvas');
canvas.width = video.videoWidth;
canvas.height = video.videoHeight;
const ctx = canvas.getContext('2d');
ctx.drawImage(video, 0, 0);
canvas.toBlob((blob) => {
  ws.send(blob); // binary message
}, 'image/jpeg', 0.8);
```

**Option B — JSON text (allows sending GPS alongside the image):**

```json
{
  "image": "<base64-encoded JPEG>",
  "gps": {
    "lat": 36.8995,
    "lng": 10.1893,
    "alt": 50,
    "accuracy": 10
  }
}
```

> **Note:** When GPS is provided by the client (browser Geolocation API), it takes priority over server-side GPS (which uses the server's IP-based location). This is more accurate for mobile devices.

**Stop command:**

```json
{ "command": "stop" }
```

---

## Receiving Messages (Server → Client)

### 1. Successful detection & saved frame

```typescript
{
  type: "result",
  session_id: "string",          // MongoDB ObjectId as string
  frame_number: number,          // 0-based frame index
  num_detections: number,
  detections: [
    {
      class_id: number,          // YOLO class index
      class_name: string,        // e.g. "D00", "D10", "D20"
      confidence: number,        // 0.0 – 1.0
      x1: number, y1: number,    // top-left corner (pixels)
      x2: number, y2: number     // bottom-right corner (pixels)
    }
  ],
  saved: true,
  image_path: "string",          // server path to saved annotated image
  gps: {
    lat: number,
    lng: number,
    alt: number | null,
    accuracy: number | null,
    timestamp: "ISO datetime string"
  }
}
```

### 2. Frame skipped (doesn't meet filter criteria)

```typescript
{
  type: "update",
  session_id: "string",
  frame_number: number,
  detections: [...],             // all raw detections
  valid_detections: number,     // count that passed area filter
  saved: false,
  reason: "does not meet filter criteria"
}
```

### 3. Error

```typescript
{
  error: "Error description string"
}
```

---

## REST Endpoints (for session history)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/camera/status` | Currently active sessions |
| `GET` | `/api/camera/sessions` | All historical sessions (latest first, max 50) |
| `GET` | `/api/camera/sessions/{session_id}` | Single session details |
| `GET` | `/api/camera/sessions/{session_id}/frames?skip=0&limit=100` | Paginated frames for a session |

### Session response shape (`LiveSessionOut`):

```typescript
{
  id: "string",
  started_at: "ISO datetime",
  ended_at: "ISO datetime | null",
  total_frames_captured: number,
  total_detections: number,
  gps_track: [
    { lat: number, lng: number, alt: number | null, accuracy: number | null, timestamp: "ISO datetime" }
  ],
  active: boolean
}
```

### Frame response shape:

```typescript
{
  id: "string",
  frame_number: number,
  image_path: "string",
  gps: { lat, lng, alt, accuracy, timestamp } | null,
  detections: [{ class_id, class_name, confidence, x1, y1, x2, y2 }]
}
```

---

## React Integration — Minimal Example

```tsx
import { useEffect, useRef, useState } from 'react';

function CameraPage() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const [results, setResults] = useState<any[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [gps, setGps] = useState<GeolocationPosition | null>(null);

  // 1. Start GPS tracking
  useEffect(() => {
    const watchId = navigator.geolocation.watchPosition(
      (pos) => setGps(pos),
      (err) => console.warn('GPS unavailable:', err.message),
      { enableHighAccuracy: true, maximumAge: 5000 }
    );
    return () => navigator.geolocation.clearWatch(watchId);
  }, []);

  // 2. Start webcam
  useEffect(() => {
    (async () => {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: 1280, height: 720 }
      });
      if (videoRef.current) videoRef.current.srcObject = stream;
    })();
  }, []);

  // 3. Open WebSocket
  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8000/api/camera/ws');
    ws.binaryType = 'arraybuffer';

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.session_id) setSessionId(msg.session_id);
      setResults((prev) => [msg, ...prev].slice(0, 50));
    };

    ws.onclose = () => console.log('WebSocket closed');
    wsRef.current = ws;
    return () => ws.close();
  }, []);

  // 4. Send frames at ~3 FPS
  useEffect(() => {
    const interval = setInterval(() => {
      const video = videoRef.current;
      const ws = wsRef.current;
      if (!video || !ws || ws.readyState !== WebSocket.OPEN) return;

      const canvas = document.createElement('canvas');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext('2d')!.drawImage(video, 0, 0);

      canvas.toBlob((blob) => {
        if (!blob) return;

        if (gps) {
          // Send as JSON with GPS
          const reader = new FileReader();
          reader.onload = () => {
            const base64 = (reader.result as string).split(',')[1];
            ws.send(JSON.stringify({
              image: base64,
              gps: {
                lat: gps.coords.latitude,
                lng: gps.coords.longitude,
                alt: gps.coords.altitude,
                accuracy: gps.coords.accuracy,
              }
            }));
          };
          reader.readAsDataURL(blob);
        } else {
          // Send as binary (faster)
          ws.send(blob);
        }
      }, 'image/jpeg', 0.8);
    }, 330); // ~3 fps

    return () => clearInterval(interval);
  }, [gps]);

  return (
    <div>
      <h1>Live Detection</h1>
      {sessionId && <p>Session: {sessionId}</p>}
      <video ref={videoRef} autoPlay playsInline muted style={{ width: 640 }} />
      <div>
        {results.map((r, i) => (
          <pre key={i}>{JSON.stringify(r, null, 2)}</pre>
        ))}
      </div>
    </div>
  );
}
```

---

## Key Notes for the Frontend

1. **Binary vs JSON:** Binary (raw JPEG bytes) is more bandwidth-efficient. Use JSON only when you need to send GPS alongside the frame.

2. **Frame rate:** The server enforces a minimum 200ms interval between frames (~5 FPS max). Sending faster is fine — extra frames are silently dropped.

3. **GPS:** Use `navigator.geolocation.watchPosition()` with `enableHighAccuracy: true`. The GPS is sent optionally with each frame. If not provided, the server falls back to IP-based geolocation.

4. **Stop session:** Send `{ "command": "stop" }` as a JSON text message, or simply close the WebSocket.

5. **Session history:** After a session ends, use the REST endpoints to browse saved frames and detections.

6. **Image serving:** Saved annotated images are stored on the server filesystem. You may need a static file mount or a dedicated endpoint to serve them to the frontend. Check if the backend already has a `/static` or `/uploads` route.

---

## Detection Classes

| Class ID | Code | Description |
|----------|------|-------------|
| 0 | D00 | Longitudinal crack |
| 1 | D10 | Transverse crack |
| 2 | D20 | Alligator crack |
| 3 | D30 | Pothole |
| 4 | D40 | Rutting, bump, depression |