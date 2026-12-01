# Frontend AI Handoff - Road Damage React Integration

This document is the integration brief for the React frontend AI.

Important: the backend in this repository is **FastAPI**, not NestJS. The frontend should integrate with the FastAPI routes and JWT auth flow described below.

## Goal

Update the React frontend so it can:

- use JWT-protected API requests
- show each logged-in user only their own videos, frames, live sessions, and diagnoses
- show admins all users and all activity
- connect to live camera WebSocket sessions with JWT auth
- display diagnosis results for frames
- support the dashboard, history views, and admin user drilldowns

## Backend Overview

Backend base URL:

- `http://localhost:8000`

Main route groups:

- `/api/videos`
- `/api/frames`
- `/api/predict`
- `/api/camera`
- `/api/stats`

## Authentication Rules

The backend expects a JWT access token on protected routes.

Frontend requirements:

- store the access token after login or token handoff
- attach `Authorization: Bearer <token>` to every protected REST request
- treat `401` as a session-expired or invalid-token state
- redirect unauthenticated users to login
- keep admin-only features hidden unless the token role indicates admin access

Important:

- this backend does **not** provide login/signup endpoints
- the frontend must receive the JWT from the existing auth system or a separate login flow

## WebSocket Auth

The live camera WebSocket is:

- `ws://localhost:8000/api/camera/ws`

Browser WebSocket clients cannot reliably set custom headers. Do **not** send
the JWT as a query parameter. Use the WebSocket subprotocol instead:

- `new WebSocket("ws://localhost:8000/api/camera/ws", ["jwt", accessToken])`

If your client can set headers, the backend also accepts:

- `Authorization: Bearer <JWT>`

## User Scope Behavior

The backend is now ownership-aware:

- normal users only see their own records
- admins can see all users and all records

This applies to:

- videos
- frames
- live sessions
- diagnoses
- stats

The frontend should not try to bypass scope rules on the client. The server is the source of truth.

## REST Endpoints To Use

### Videos

- `POST /api/videos/upload`
- `GET /api/videos`
- `GET /api/videos/{video_id}`
- `DELETE /api/videos/{video_id}`
- `POST /api/videos/{video_id}/process`

### Prediction Status and Summary

- `GET /api/predict/status/{video_id}`
- `GET /api/predict/{video_id}/summary`

### Frames

- `GET /api/frames`
- `GET /api/frames/{frame_id}`

### Frame Diagnosis

- `GET /api/frames/{frame_id}/diagnosis`
- `POST /api/frames/{frame_id}/diagnosis`

Optional query params for diagnosis:

- `force_refresh=true`
- `currency=TND`
- `region_hint=Tunisia`

### Camera

- `GET /api/camera/status`
- `GET /api/camera/sessions`
- `GET /api/camera/sessions/{session_id}`
- `GET /api/camera/sessions/{session_id}/frames`
- `POST /api/camera/sessions/{session_id}/stop`
- `WS /api/camera/ws`

### Stats

- `GET /api/stats/dashboard`
- `GET /api/stats/detections-over-time`
- `GET /api/stats/by-class`
- `GET /api/stats/daily`
- `GET /api/stats/sessions`
- `GET /api/stats/users`
- `GET /api/stats/users/{user_id}`
- `GET /api/stats/users/{user_id}/activity`

## Frontend Pages / Views To Implement

### 1. Login / Token Entry

If the app already has auth:

- store the JWT
- decode role and user info if available

If the app does not have auth:

- provide a simple token entry flow for development
- persist the token in `localStorage`

### 2. Protected Dashboard

Show:

- total videos
- total frames
- total detections
- detections by class
- recent videos

For admins:

- show a user list
- allow switching the dashboard to a specific user
- show the currently active sessions count

### 3. Videos Page

Show:

- uploaded videos
- status: uploaded, processing, done, error
- upload form
- optional GPX upload
- process button
- delete button

After upload:

- keep the user on the list
- refresh the video list

### 4. Video Detail Page

Show:

- video metadata
- processing status
- summary by class
- saved frames belonging to that video

### 5. Frames Page

Show:

- frames list
- frame image preview
- GPS data if present
- detections
- link to diagnosis

### 6. Frame Diagnosis Panel

On a selected frame:

- first call `GET /api/frames/{frame_id}/diagnosis`
- if `404`, show an `Analyze` button
- on click, call `POST /api/frames/{frame_id}/diagnosis`
- show the returned diagnosis result

Recommended UI fields:

- damage type
- severity level
- repair method
- materials
- equipment
- labor hours
- time to repair
- estimated cost range
- safety risk
- confidence note
- reasoning summary
- disclaimer
- on-site inspection flag

### 7. Live Camera Page

The camera page should:

- open a WebSocket to `/api/camera/ws` with protocols `['jwt', accessToken]`
- capture webcam frames
- optionally attach geolocation data
- send frames as:
  - binary JPEG, or
  - JSON with `{ image, gps }`
- show the live inference results
- show session ID and status
- allow stop / disconnect

Useful live response types:

- `result`
- `update`
- `error`

### 8. Sessions History

Show:

- historical camera sessions
- session detail
- frames for each session
- GPS track if present

Admins should be able to see all sessions.
Normal users should only see their own.

### 9. Admin Users View

Show:

- all users
- per-user counts for videos, frames, live sessions, diagnoses
- active session count
- recent activity for each user
- drilldown into one user’s activity

Use:

- `GET /api/stats/users`
- `GET /api/stats/users/{user_id}`
- `GET /api/stats/users/{user_id}/activity`

## Suggested React State / Architecture

Use a shared API client:

- Axios or fetch wrapper
- inject bearer token automatically
- centralize 401 handling

Use route guards:

- if no token, redirect to login
- if non-admin, hide admin routes

Use query keys / cache keys by user:

- dashboard
- videos
- frames
- sessions
- diagnoses

Use loading and empty states for:

- no videos yet
- no frames yet
- no diagnosis yet
- no active sessions

## Important Data Notes

### Video uploads

Video upload accepts:

- `file` required
- `gpx_file` optional

### Frames and images

Frame documents include:

- `image_path`
- `gps`
- `detections`
- `user_id`

The frontend may need a backend static/image endpoint if it wants to display those files directly in the browser.

### Diagnosis data

Diagnosis results are cached per frame and should be shown from:

- `GET /api/frames/{frame_id}/diagnosis`

If cached data exists, show it immediately.

## WebSocket Payloads

Send a live frame as either:

### Binary JPEG

- raw binary image data

### JSON with GPS

```json
{
  "image": "<base64 jpeg>",
  "gps": {
    "lat": 36.8995,
    "lng": 10.1893,
    "alt": 52.1,
    "accuracy": 8.2
  }
}
```

Stop command:

```json
{ "command": "stop" }
```

## Recommended Integration Order

1. Build the shared API client and JWT storage.
2. Add protected routes and role-aware navigation.
3. Wire the dashboard to `/api/stats/dashboard`.
4. Wire videos upload/list/detail/process views.
5. Wire frames list/detail views.
6. Wire diagnosis fetch and analyze actions.
7. Wire the live camera WebSocket with token auth.
8. Add admin user overview and per-user drilldown views.
9. Add polish, loading states, and empty states.

## Acceptance Criteria

The frontend integration is complete when:

- a user can log in or provide a token
- protected requests send the JWT correctly
- the dashboard shows only the current user’s data unless admin
- a user can upload and process a video
- a user can browse their frames
- a user can view and generate frame diagnosis
- live camera frames work over WebSocket with JWT auth
- an admin can browse all users and all user activity

## Suggested Environment Variables

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

If your app uses another build tool, adapt the variable names accordingly.

