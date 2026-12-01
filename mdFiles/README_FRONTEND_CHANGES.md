# Frontend Integration Notes — Backend Changes

This document summarizes the backend changes that affect the frontend team.

## Summary

The backend now supports:
- optional GPX upload for video processing
- per-frame GPS assignment for processed videos
- better GPS handling for live camera WebSocket sessions
- additional metadata in video and frame responses

These changes are backward-compatible for existing frontend calls.

---

## 1) Video upload now accepts an optional GPX file

### New upload field

Endpoint:
- POST /api/videos/upload

Form-data fields:
- file: video file (required)
- gpx_file: GPX file (optional)

### Example

```http
POST /api/videos/upload
Content-Type: multipart/form-data

file=@road_scan.mp4
gpx_file=@route.gpx
```

### What changes in the response

The video response now includes:
- gpx_path: string | null
- gps_source: string | null

Example:

```json
{
  "id": "6808b0f8d7b2f4f0f2e1c9a1",
  "filename": "road_scan.mp4",
  "status": "uploaded",
  "fps": 30,
  "frame_count": 450,
  "gps": {
    "lat": 36.8995,
    "lng": 10.1893,
    "alt": null,
    "accuracy": null,
    "timestamp": "2026-08-03T10:00:00Z"
  },
  "gpx_path": "/uploads/route.gpx",
  "gps_source": "gpx",
  "created_at": "2026-08-03T10:00:00Z"
}
```

### Notes for frontend
- If a GPX file is provided, the backend will assign GPS to each processed frame by interpolating the route timeline.
- If no GPX file is provided, the backend falls back to server-side GPS.

---

## 2) Processed frames now include GPS

For uploaded videos, after processing completes, each saved frame document contains:
- gps: object with lat/lng/alt/accuracy/timestamp

### Frame response shape

```json
{
  "id": "frame-id",
  "video_id": "video-id",
  "frame_number": 12,
  "image_path": "/saved/frame.jpg",
  "gps": {
    "lat": 36.8995,
    "lng": 10.1893,
    "alt": 52.1,
    "accuracy": 5.2,
    "timestamp": "2026-08-03T10:00:12Z"
  },
  "detections": []
}
```

### Notes for frontend
- Existing frame-list endpoints can continue to be used.
- The GPS field is now available per frame when the backend has processed the video.

---

## 3) Live camera WebSocket now supports client GPS

### WebSocket endpoint

```text
ws://localhost:8000/api/camera/ws
```

### Recommended payload format

The frontend should send frames as JSON when GPS should be included.

```json
{
  "image": "<base64-encoded-jpeg>",
  "gps": {
    "lat": 36.8995,
    "lng": 10.1893,
    "alt": 52.1,
    "accuracy": 8.2
  }
}
```

### Why this matters

When the client sends GPS, the backend uses it as the primary source for that frame. This is more accurate than server-side fallback GPS for phone or browser camera sessions.

### Binary frames are still supported

The backend also accepts raw binary JPEG frames. If no GPS is supplied in the JSON payload, the backend will use its fallback GPS logic.

---

## 4) WebSocket responses now include GPS per result

When a frame is processed, the backend sends a response like this:

```json
{
  "type": "result",
  "session_id": "abc123",
  "frame_number": 5,
  "num_detections": 2,
  "detections": [],
  "saved": true,
  "image_path": "/tmp/frame.jpg",
  "gps": {
    "lat": 36.8995,
    "lng": 10.1893,
    "alt": 52.1,
    "accuracy": 8.2,
    "timestamp": "2026-08-03T10:00:05Z"
  }
}
```

### Notes for frontend
- You can use the gps field directly in the WebSocket result payload.
- If you need a GPS track for the session, you can also read the session history endpoints.

---

## 5) Session endpoints

The camera session endpoints remain available:
- GET /api/camera/status
- GET /api/camera/sessions
- GET /api/camera/sessions/{session_id}
- GET /api/camera/sessions/{session_id}/frames

These responses now include GPS-related data as part of the session and frame payloads.

---

## 6) Recommended frontend behavior

### For live camera

Use the browser or phone geolocation API and include the latest coordinates in each WebSocket message.

Example approach:
```ts
navigator.geolocation.watchPosition((pos) => {
  const payload = {
    image: base64Image,
    gps: {
      lat: pos.coords.latitude,
      lng: pos.coords.longitude,
      alt: pos.coords.altitude ?? null,
      accuracy: pos.coords.accuracy ?? null
    }
  };

  ws.send(JSON.stringify(payload));
});
```

### For uploaded video processing

If you have a GPX route from the recording device, include it during upload.

---

## 7) Important compatibility note

No existing endpoints were removed.
The changes are additive:
- new optional upload field for GPX
- new metadata fields in video responses
- new GPS information in frame and WebSocket payloads

If you want, the backend team can also provide a small example React/WebSocket client snippet that matches this contract.
