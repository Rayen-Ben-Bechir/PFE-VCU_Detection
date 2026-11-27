# Road Damage YOLO Backend

This repository contains a FastAPI backend for YOLO-based road damage detection. It is designed as a reference implementation that can be adapted to another visual detection project, such as street-sign detection, while keeping the same product capabilities:

- video upload and batch processing
- live camera/WebSocket inference
- GPS tagging
- optional GPX track ingestion
- saved frame gallery
- filtered detection storage
- statistics and dashboards
- AI diagnosis/analysis on saved frames
- JWT-based ownership and admin access control

If you are handing this project to another AI to rebuild it for a different object category, treat this repo as the blueprint for the backend architecture and user flows, not just the model logic.

 Important!!!!!! : ignore the part of the AI diagnosis/analysis on saved frames

## What This Project Does

The backend accepts either:

1. an uploaded video, which is processed asynchronously frame by frame
2. live camera frames over WebSocket, which are processed in real time

For each frame that passes the filter rules, the backend:

- runs YOLO inference
- filters detections by image region
- draws bounding boxes on the image
- saves the annotated frame to disk
- writes YOLO-format labels to disk
- stores metadata in MongoDB
- attaches GPS coordinates

The backend also provides:

- dashboard statistics
- user-scoped and admin-scoped data access
- cached Gemini-powered diagnosis for a saved frame

## Core Stack

- Python 3.10+
- FastAPI
- Uvicorn
- MongoDB
- OpenCV
- Ultralytics YOLO
- GPX parsing with `gpxpy`
- JWT auth with `PyJWT`
- Optional Gemini API for diagnosis

## High-Level Architecture

```text
Client App
  - React frontend, mobile web app, or any HTTP/WebSocket client
  - uploads videos
  - streams live camera frames
  - shows dashboard, frames, sessions, diagnoses
        |
        | HTTP + WebSocket
        v
FastAPI Backend
  - /api/videos      video upload, list, delete, process
  - /api/frames      frame list, frame detail, image serving
  - /api/predict     processing status and summary
  - /api/camera      live WebSocket and session management
  - /api/stats       dashboard and analytics
  - /api/frames/*/diagnosis
        |
        | services
        v
Service Layer
  - predictor.py     YOLO inference
  - filter.py        frame/detection filtering
  - gps.py           location lookup
  - gpx.py           GPX parsing and interpolation
  - storage.py       file IO
  - visualizer.py    bounding box rendering
  - diagnosis.py     Gemini frame analysis
  - auth.py          JWT and ownership checks
        |
        v
MongoDB + Filesystem
  - MongoDB collections for videos, frames, sessions, diagnoses
  - uploads/ for raw videos and GPX files
  - runs/detect/frames_db/ for filtered frames and labels
```

## Project Structure

```text
backend/
  main.py              FastAPI entry point
  config.py            Paths, thresholds, model settings, auth settings
  database.py          MongoDB connection and collection helpers
  models.py            Pydantic schemas
  routes/
    videos.py          Upload, list, get, delete, process videos
    frames.py          List frames and serve frame images
    predict.py         Processing status and per-video summary
    camera.py          Live WebSocket and live sessions
    stats.py           Dashboard and analytics
    diagnoses.py       Gemini diagnosis endpoints
  services/
    auth.py            JWT validation, ownership, admin checks
    predictor.py       YOLO inference for image/video
    filter.py          Keep only relevant detections/frames
    gps.py             Server-side GPS fallback lookup
    gpx.py             Parse GPX tracks and assign them to frames
    storage.py         Save/delete videos, frames, and labels
    visualizer.py      Draw boxes and labels on frames
    diagnosis.py       Gemini-based frame analysis
frontend/
  ... documentation and integration notes
dataset/
  images/, labels/     training/validation data
runs/detect/
  road_damage_v1/      trained model and training artifacts
uploads/
  raw uploaded videos and GPX files
```

## Main User Flows

### 1. Upload and Process a Video

1. User uploads a video with `POST /api/videos/upload`
2. Optional GPX file is uploaded alongside it
3. Backend stores the raw files in `uploads/`
4. Backend creates a video record in MongoDB with status `uploaded`
5. User triggers processing with `POST /api/videos/{video_id}/process`
6. Backend processes the video in a background task
7. Each selected frame is saved and indexed in MongoDB
8. Video status becomes `done` or `error`

### 2. Live Camera Session

1. Client connects to `WS /api/camera/ws`
2. Client sends frames as binary JPEG or JSON base64
3. Client may also send GPS data in the JSON payload
4. Backend runs YOLO inference on each frame
5. Backend filters and stores only relevant frames
6. Backend keeps session counters and GPS track
7. Client receives live results back from the server

### 3. Browse Frames and Run Diagnosis

1. User fetches frame list with `GET /api/frames`
2. User opens a saved frame with `GET /api/frames/{frame_id}`
3. User loads the annotated image with `GET /api/frames/{frame_id}/image`
4. User asks for an AI diagnosis with `POST /api/frames/{frame_id}/diagnosis`
5. Backend caches the diagnosis in MongoDB and reuses it until expiration

### 4. View Stats and Activity

1. Dashboard pulls totals and recent uploads
2. Stats routes aggregate detections over time, by class, and by day
3. Admin users can view global user summaries and activity drilldowns

## Authentication and Authorization

This backend uses JWT bearer authentication.

### REST Requests

All protected REST endpoints expect:

```http
Authorization: Bearer <JWT>
```

### WebSocket Requests

For live camera sessions, the token can be sent either as:

- `Authorization: Bearer <JWT>` header
- query string token `?token=<JWT>`

### Ownership Rules

- normal users can only see their own videos, frames, sessions, and diagnoses
- admins can see all users and all records
- ownership is determined from the JWT claims stored in MongoDB documents

### JWT Claims Used

The backend tries to extract:

- user ID from `user_id`, `userId`, `sub`, `id`, or `_id`
- name from `name`, `fullName`, or `username`
- email from `email`
- role from `role`, `userRole`, or `roles[0]`

## Data Model

### `videos` collection

Stores uploaded videos and their processing state.

Key fields:

- `_id`
- `filename`
- `filepath`
- `status`
- `fps`
- `frame_count`
- `gps`
- `gpx_path`
- `gps_source`
- `error_message`
- `user_id`
- `user_name`
- `user_email`
- `user_role`
- `created_at`

Video status lifecycle:

- `uploaded`
- `processing`
- `done`
- `error`

### `frames` collection

Stores every frame that passes filtering.

Key fields:

- `_id`
- `video_id` or `session_id`
- `frame_number`
- `image_path`
- `gps`
- `detections`
- owner fields
- `created_at`

Each detection contains:

- `class_id`
- `class_name`
- `confidence`
- `x1`, `y1`, `x2`, `y2`

### `live_sessions` collection

Stores live camera session metadata.

Key fields:

- `_id`
- `user_id`
- `started_at`
- `ended_at`
- `total_frames_captured`
- `total_detections`
- `gps_track`
- `active`

### `diagnoses` collection

Stores Gemini analysis output per frame.

Key fields:

- `frame_id`
- `image_hash`
- `model_name`
- `model_version`
- `prompt_version`
- `region_hint`
- `status`
- `latency_ms`
- `token_usage`
- `expires_at`
- `created_at`
- `updated_at`
- diagnosis fields such as severity, repair method, cost range, etc.

## Detection Pipeline

### Video Pipeline

The batch video pipeline is:

1. open the video with OpenCV
2. process every `VID_STRIDE`-th frame
3. run YOLO inference
4. keep only detections in the configured road area
5. keep the frame only if it has 1 to 3 valid detections
6. annotate the frame with bounding boxes
7. save the annotated image
8. save the label file in YOLO normalized format
9. attach GPS
10. insert a frame document into MongoDB

### Live Camera Pipeline

The live camera pipeline is similar, but operates on each WebSocket frame:

1. decode the incoming frame
2. run YOLO inference
3. filter detections by valid region
4. reject frames that do not meet the criteria
5. save the frame and label file if accepted
6. store metadata in MongoDB
7. update session counters
8. send a result payload back to the client

### Filtering Rules

The current backend uses spatial filtering so it keeps detections that are likely to belong to the road area.

The default logic is:

- keep detections in the lower portion of the image
- avoid the far left and far right edges
- reject frames with zero valid detections
- reject frames with too many valid detections

This is important for adaptation:

- for street-sign detection, the filter logic may need to change completely
- instead of road-area filtering, you might filter by sign-region logic or skip filtering altogether

## GPS and GPX

### Server-side GPS

If no client GPS is available, the backend tries:

1. Windows Location API via `winsdk`
2. IP geolocation fallback via `ipapi.co`
3. default `0,0` if both fail

### GPX Uploads

When a GPX file is uploaded with a video:

- it is stored in `uploads/`
- the track is parsed into points
- frame GPS is interpolated from the GPX points based on frame position in the video

This allows video frames to inherit approximate location data even when the raw video file itself has no embedded GPS.

### Live Camera GPS

For live sessions, the client can send GPS directly with each frame.

That client-provided GPS has priority over server-side fallback GPS.

## File Storage Layout

Raw uploads:

```text
uploads/
  your_video.mp4
  your_track.gpx
```

Saved filtered frames:

```text
runs/detect/frames_db/<video_id>/
  frame_000000.jpg
  frame_000025.jpg
  ...
  labels/
    frame_000000.txt
    frame_000025.txt
```

Training artifacts and model weights:

```text
runs/detect/road_damage_v1/weights/best.pt
```

## YOLO Model Configuration

The current backend loads the model from:

```text
runs/detect/road_damage_v1/weights/best.pt
```

Model/inference settings live in `backend/config.py`:

- `CONFIDENCE_THRESHOLD = 0.25`
- `IMAGE_SIZE = 640`
- `DEVICE = "cpu"`
- `VID_STRIDE = 25`

The current class map is:

- `0 -> pothole`
- `1 -> crack`
- `2 -> manhole`

For a street-sign project, this is one of the first things you would replace:

- retrained YOLO weights
- updated class names
- any class-specific colors
- any downstream dashboard labels

## API Surface

### Videos

- `POST /api/videos/upload`
- `GET /api/videos`
- `GET /api/videos/{video_id}`
- `DELETE /api/videos/{video_id}`
- `POST /api/videos/{video_id}/process`

### Prediction

- `GET /api/predict/status/{video_id}`
- `GET /api/predict/{video_id}/summary`

### Frames

- `GET /api/frames`
- `GET /api/frames/{frame_id}`
- `GET /api/frames/{frame_id}/image`

### Diagnosis

- `GET /api/frames/{frame_id}/diagnosis`
- `POST /api/frames/{frame_id}/diagnosis`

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

## Response Shapes

### Video upload response

Returns `VideoOut`, including:

- file metadata
- processing status
- GPS
- upload timestamp

### Frame list response

Returns `FrameListItem`, including:

- frame ID
- video/session ownership
- GPS
- detection count
- classes found
- `confidence` (highest detection confidence in the frame)

### Frame detail response

Returns `FrameOut`, including:

- all detections
- full image path
- GPS
- ownership metadata

### Live session response

Returns `LiveSessionOut`, including:

- start/end timestamps
- frame count
- detection count
- GPS track

### Diagnosis response

Returns `DiagnosisOut`, including:

- damage type
- severity
- repair method
- materials
- equipment
- labor and time estimates
- cost range
- safety risk
- reasoning summary
- disclaimer
- cache metadata

## Frontend Integration Contract

The frontend is expected to:

- send JWTs on protected REST endpoints
- send JWTs on the live camera WebSocket
- show only the current user's data unless the user is an admin
- poll processing status for uploaded videos
- request frame diagnoses on demand
- display session history and frame galleries

Recommended UI sections:

- dashboard
- video upload and processing
- video detail page
- frame gallery
- diagnosis panel
- live camera page
- session history
- admin user activity view

## Practical Rebuild Notes For a Street-Signs Project

If you want another AI to recreate this backend for street-sign detection, tell it to keep the architecture and swap only the domain-specific parts.

Keep:

- FastAPI structure
- MongoDB collections
- upload/process workflow
- live WebSocket workflow
- GPS/GPX handling
- filtering/saving/storage logic
- dashboard/statistics endpoints
- JWT ownership model
- diagnosis caching pattern if you still want an AI analysis layer

Replace:

- YOLO class names
- trained weights
- class colors
- any label text and chart labels
- any domain-specific diagnosis prompt
- any filtering logic that is specific to road damage

Potential street-sign-specific changes:

- detection classes such as stop, speed-limit, yield, no-entry, pedestrian-crossing
- different annotation colors
- different downstream analytics
- optional OCR or sign attribute extraction

## Environment Variables

The backend loads `.env` from the project root.

Useful variables:

```env
AUTH_JWT_SECRET=...
AUTH_JWT_PUBLIC_KEY=...
AUTH_JWT_ALGORITHM=HS256
AUTH_JWT_AUDIENCE=...
AUTH_JWT_ISSUER=...
AUTH_ADMIN_ROLES=admin,superadmin

GEMINI_API_KEY=...
GEMINI_MODEL=gemini-3.6-flash
DIAGNOSIS_DEFAULT_CURRENCY=TND
DIAGNOSIS_DEFAULT_REGION_HINT=Tunisia
DIAGNOSIS_CACHE_TTL_HOURS=168
```

Database and model-related defaults are currently defined in `backend/config.py`:

- MongoDB URI: `mongodb://localhost:27017`
- MongoDB database: `road_damage`
- model path: `runs/detect/road_damage_v1/weights/best.pt`

## Installation

Install dependencies with:

```bash
pip install -r requirements.txt
```

The current dependency set includes:

- `fastapi`
- `uvicorn[standard]`
- `pymongo`
- `opencv-python`
- `numpy`
- `ultralytics`
- `gpxpy`
- `google-genai`
- `PyJWT`

Optional extras used by the GPS fallback:

- `winsdk`
- `requests`

## Running The Backend

Start the server from the project root:

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

On startup the app:

- loads the YOLO model
- pings MongoDB
- registers all API routers
- exposes Swagger docs at `/docs`

## Important Implementation Details

### Background processing

Video processing runs in an `asyncio` background task. That means:

- the upload request returns immediately
- processing continues in the background
- the client should poll for status

### Image serving

Saved frame images are served through `GET /api/frames/{frame_id}/image`.

The endpoint checks:

- authentication
- ownership
- that the file exists
- that the file stays inside the configured frames directory

### Diagnosis caching

Diagnosis results are cached by frame.

The cache key effectively depends on:

- frame image hash
- prompt version
- model name
- expiration time

If the frame image or prompt version changes, the diagnosis is recomputed.

### Admin summaries

Admin activity views are aggregated from the stored content itself, not from a separate user table.

## Testing

There is at least one GPX test module:

- `backend/tests/test_gpx.py`

That test suite verifies:

- GPX parsing
- frame-to-track GPS interpolation

## Notes And Caveats

- This project is tuned for road damage classes, not street signs.
- Some front-end helper docs in `frontend/` may be more specific than the backend itself; always treat the backend code as the source of truth.
- The frame filtering logic is domain-specific and will likely need adjustment for a new object category.
- The diagnosis subsystem is optional. If the new project does not need AI repair estimates, it can be removed without affecting the core detection pipeline.

## Short Handoff Prompt For Another AI

If you want to paste only the most important request into another AI, use this:

```text
Rebuild this backend for street-sign detection, but keep the same architecture and functionality:
- FastAPI + MongoDB backend
- video upload and async processing
- live camera WebSocket inference
- GPS + optional GPX support
- saved frame gallery and image serving
- per-frame detection storage
- statistics/dashboard endpoints
- JWT ownership and admin scoping
- optional cached AI analysis for saved frames

Replace the road-damage-specific parts:
- model weights
- class labels
- class colors
- filtering logic
- any diagnosis prompt text

Preserve the API style, data flow, and storage layout as much as possible.
```
