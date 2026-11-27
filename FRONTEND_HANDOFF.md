# Street Signs Frontend Handoff

Build the React frontend against the NestJS authentication service and the FastAPI detection service. NestJS owns users and login; FastAPI owns videos, frames, GPS, camera sessions, condition classification, and statistics.

## Development URLs

```env
VITE_AUTH_API_URL=http://localhost:3000
VITE_DETECTION_API_URL=http://localhost:8000
```

FastAPI docs: `http://localhost:8000/docs`

FastAPI CORS allows `http://localhost:5173` and `http://127.0.0.1:5173`.

## Authentication

Use the access token returned by NestJS. Attach it to every protected REST request:

```http
Authorization: Bearer <access_token>
```

The JWT is HS256 and contains at least:

```json
{"sub":"user-id","name":"User Name","email":"user@example.com","role":"user"}
```

FastAPI also accepts `user_id`, `userId`, `id`, or `_id` as the user ID, and `roles[0]` as a role fallback. Admin roles are `admin` and `superadmin`.

On `401`, clear the token and redirect to the NestJS login flow. On `403`, show an authorization error and do not retry.

## Video Workflow

1. `POST /api/videos/upload` as `multipart/form-data`, field name `file`.
2. Store the returned `video_id`.
3. Optional: `POST /api/videos/{video_id}/gpx`, also with a `file` field.
4. `POST /api/videos/{video_id}/process`.
5. Poll `GET /api/predict/status/{video_id}` every 1–3 seconds.
6. Stop polling on `done` or `error`.
7. Load frames with `GET /api/frames?video_id={video_id}`.
8. Load an annotated image with `GET /api/frames/{frame_id}/image`.
9. Load full detection metadata with `GET /api/frames/{frame_id}`.
10. Request condition classification with `POST /api/frames/{frame_id}/diagnosis`.

Processing statuses are `uploaded`, `processing`, `done`, and `error`.

Optional processing body:

```json
{"sample_every_sec":1,"confidence_threshold":0.25,"image_size":640,"device":"cpu"}
```

Video endpoints:

```text
GET    /api/videos
GET    /api/videos/{video_id}
DELETE /api/videos/{video_id}
```

Do not display `filepath` directly. It is a server-side path.

## Condition Classification

This project does not use Gemini. The backend uses the trained `CLASSIFY_MODEL` and returns the classes `good` and `damaged`.

Request:

```http
POST /api/frames/{frame_id}/diagnosis
```

Example:

```json
{
  "frame_id":"frame-id",
  "status":"completed",
  "sign_type":"Indic-parking",
  "condition":"damaged",
  "condition_percentages":{"damaged":91.42,"good":8.58},
  "needs_human_repair":true,
  "confidence":91.42,
  "signs":[
    {"sign_type":"Indic-parking","condition":"damaged","confidence":91.42,"condition_percentages":{"damaged":91.42,"good":8.58}}
  ],
  "disclaimer":"Classification result; human verification is recommended before repair decisions.",
  "model_name":"runs\\classify\\train\\weights\\best.pt",
  "cached":false,
  "created_at":"2026-11-23T10:00:00Z"
}
```

Display `needs_human_repair` prominently. A classification is a recommendation for human review, not an automatic repair order. A repeated request can return `cached: true`.

## Frames and GPS

Frame list item shape:

```json
{
  "frame_id":"id",
  "video_id":"video-id",
  "frame_number":12,
  "detection_count":1,
  "classes_found":["Att-STOP"],
  "gps":{"latitude":36.8065,"longitude":10.1815}
}
```

The backend supports GPX upload and interpolates track points onto processed frames. It also accepts client GPS for live camera frames. If client GPS is absent, it uses the server fallback location.

## Dashboard and Statistics

```text
GET /api/stats/dashboard
GET /api/stats/by-class
GET /api/stats/detections-over-time
GET /api/stats/daily
GET /api/stats/sessions
GET /api/stats/users                 admin only
GET /api/stats/users/{user_id}
GET /api/stats/users/{user_id}/activity
```

Dashboard response:

```json
{"videos":12,"frames":148,"detections":203,"classes":{"Att-STOP":21,"Indic-parking":18}}
```

## Live Camera WebSocket

Connect with the NestJS token:

```text
ws://localhost:8000/api/camera/ws?token=<access_token>
```

First message:

```json
{"type":"session_started","session_id":"session-id"}
```

Preferred client message, containing a base64 JPEG and optional GPS:

```json
{"image":"base64-encoded-jpeg","gps":{"latitude":36.8065,"longitude":10.1815}}
```

Binary JPEG messages are also accepted, but cannot include GPS. Result message:

```json
{
  "type":"frame_result",
  "session_id":"session-id",
  "frame_number":4,
  "detections":[{"class_id":0,"class_name":"Att-STOP","confidence":0.88,"x1":100,"y1":80,"x2":260,"y2":240}],
  "gps":{"latitude":36.8065,"longitude":10.1815},
  "saved_frame":{"frame_id":"camera-frame-id","session_id":"session-id","frame_number":4}
}
```

Only frames with detections are saved.

Camera endpoints:

```text
GET  /api/camera/status
GET  /api/camera/sessions
GET  /api/camera/sessions/{session_id}
GET  /api/camera/sessions/{session_id}/frames
POST /api/camera/sessions/{session_id}/stop
```

Close the WebSocket when leaving the page. The backend closes the session on disconnect.

## Recommended React Pages

Build in this order:

1. Auth-aware application shell and protected routes.
2. Dashboard with totals and charts.
3. Video upload and processing page.
4. Video detail page with status polling.
5. Frame gallery and frame detail drawer.
6. Good/damaged condition result panel.
7. Live camera page with reconnect handling.
8. Session history.
9. Admin statistics and activity pages.

## Frontend State Rules

- Keep the NestJS token in the existing auth context.
- Cancel polling when components unmount.
- Disable duplicate process requests.
- Treat WebSocket disconnects as recoverable.
- Show loading, empty, error, and retry states.
- Use frame image endpoints rather than server filesystem paths.
- Keep `video_id`, `frame_id`, and `session_id` in route/query state where useful.

## Local Setup

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

NestJS should run on port `3000`; MongoDB should be available at `mongodb://localhost:27017/street_signs`.

## Acceptance Checks

- No token returns `401` on protected endpoints.
- A NestJS user token sees only that user’s data.
- An admin token can access global statistics.
- Video processing reaches `done` or returns an error.
- Frames contain detections and optional GPS.
- Condition results contain both percentages and `needs_human_repair`.
- GPX coordinates appear on processed frames.
- WebSocket authentication works with `?token=`.
- Camera detections are saved in the session frames endpoint.
- MongoDB data remains after restarting FastAPI.
