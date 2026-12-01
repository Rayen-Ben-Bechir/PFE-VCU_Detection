# Road Damage Diagnosis Integration Guide

This document explains how the React frontend should integrate the Gemini-powered frame diagnosis feature.

The feature lets the frontend:

- pick a saved frame
- request a repair diagnosis from the backend
- show the result as a preliminary repair estimate
- reuse cached results when available

The backend already handles:

- loading the frame image from disk
- sending the image + frame metadata to Gemini
- validating the model response
- storing the diagnosis in MongoDB

The returned human-readable diagnosis text is in Arabic. Keep the UI labels in Arabic too if that matches the rest of the frontend.

---

## 1) What the frontend should call

Use these endpoints:

- `POST /api/frames/{frame_id}/diagnosis`
- `GET /api/frames/{frame_id}/diagnosis`

The base backend URL is the same one used everywhere else in the app, for example:

```text
http://localhost:8000
```

---

## 2) Recommended frontend flow

1. Load the list of frames with `GET /api/frames`.
2. Let the user click a frame.
3. Show the frame image with detections.
4. Show a button like `Analyze repair cost`.
5. When the user clicks the button, call `POST /api/frames/{frame_id}/diagnosis`.
6. Show the returned diagnosis in a side panel, drawer, or modal.
7. If the user revisits the same frame later, call `GET /api/frames/{frame_id}/diagnosis` first.
8. If cached data exists, render it immediately.
9. If not, let the user press `Analyze` to generate one.

---

## 3) Endpoint behavior

### `POST /api/frames/{frame_id}/diagnosis`

This generates a new diagnosis or returns the cached one if it is still valid.

The backend currently defaults to:

- currency: `TND`
- region: `Tunisia`

So the frontend does not need to send these values unless you later want them configurable.

Optional query parameters:

- `force_refresh=true` to ignore cache and recompute
- `currency=TND` if you want to override the default
- `region_hint=Tunisia` if you want to override the default

Example:

```text
POST /api/frames/6a70c88b790aa79e2c36ad2c/diagnosis?force_refresh=true
```

### `GET /api/frames/{frame_id}/diagnosis`

This returns the stored diagnosis for that frame.

If no diagnosis exists yet, the backend returns `404`.

---

## 4) Response shape

The diagnosis response is the same document shape returned from MongoDB for that frame diagnosis.

That means the frontend can rely on the payload as the source of truth and display every field it needs without guessing.

Example:

```json
{
  "id": "66b1a1234567890abc123456",
  "frame_id": "6a70c88b790aa79e2c36ad2c",
  "image_hash": "a1b2c3d4...",
  "model_name": "gemini-3.6-flash",
  "model_version": null,
  "prompt_version": "v1",
  "region_hint": "Tunisia",
  "image_path": "runs/detect/frames_db/...",
  "status": "completed",
  "latency_ms": 3842,
  "token_usage": {
    "prompt_token_count": 0,
    "candidates_token_count": 0,
    "total_token_count": 0
  },
  "expires_at": "2026-08-11T10:00:00Z",
  "created_at": "2026-08-04T10:00:00Z",
  "updated_at": "2026-08-04T10:00:00Z",
  "damage_type": "pothole",
  "severity_level": "moderate",
  "repair_method": "إصلاح موضعي بالحفر والتنظيف ثم الردم بخليط إسفلتي مع الدمك",
  "material_list": [
    "خليط إسفلتي",
    "مادة لاصقة",
    "مواد تنظيف السطح"
  ],
  "equipment_list": [
    "مطرقة تكسير",
    "مدحلة اهتزازية",
    "معدات تنظيف السطح"
  ],
  "labor_hours": 2.5,
  "time_to_repair_hours": 3,
  "estimated_cost_min": 120,
  "estimated_cost_max": 220,
  "currency": "TND",
  "confidence_note": "الثقة متوسطة لأن الصورة تُظهر ضررًا واضحًا في سطح الطريق، لكن العمق الدقيق لا يمكن تأكيده من إطار واحد فقط.",
  "safety_risk": "medium",
  "reasoning_summary": "يبدو أن الضرر موضعي ومناسب لإصلاح حفرة أو تشقق سطحي بشكل محدود.",
  "disclaimer": "هذا تقدير أولي فقط، ويجب إجراء معاينة ميدانية قبل اعتماد أي أشغال.",
  "requires_on_site_inspection": true
}
```

### Full field list

This is the complete set of fields the frontend can expect from the diagnosis document:

- `id`
- `frame_id`
- `image_hash`
- `model_name`
- `model_version`
- `prompt_version`
- `region_hint`
- `image_path`
- `status`
- `latency_ms`
- `token_usage`
- `expires_at`
- `created_at`
- `updated_at`
- `damage_type`
- `severity_level`
- `repair_method`
- `material_list`
- `equipment_list`
- `labor_hours`
- `time_to_repair_hours`
- `estimated_cost_min`
- `estimated_cost_max`
- `currency`
- `confidence_note`
- `safety_risk`
- `reasoning_summary`
- `disclaimer`
- `requires_on_site_inspection`

### What each field means

- `id`: MongoDB ObjectId of the diagnosis document.
- `frame_id`: the frame this diagnosis belongs to.
- `image_hash`: hash of the frame image used for caching and refresh checks.
- `model_name`: Gemini model used.
- `model_version`: version returned by the SDK or API, if available.
- `prompt_version`: backend prompt version for cache invalidation.
- `region_hint`: pricing region used for the estimate.
- `image_path`: filesystem path to the saved frame.
- `status`: current diagnosis status, usually `completed`.
- `latency_ms`: time spent generating the diagnosis.
- `token_usage`: token counts returned by the model, if available.
- `expires_at`: cache expiration timestamp.
- `created_at`: first creation time of the diagnosis document.
- `updated_at`: last update time of the diagnosis document.
- `damage_type`: predicted damage type, such as pothole or crack.
- `severity_level`: one of `minor`, `moderate`, `severe`.
- `repair_method`: Arabic explanation of the recommended repair method.
- `material_list`: Arabic list of materials to use.
- `equipment_list`: Arabic list of tools and equipment to use.
- `labor_hours`: estimated crew labor hours.
- `time_to_repair_hours`: estimated total repair time.
- `estimated_cost_min`: minimum estimated cost in TND.
- `estimated_cost_max`: maximum estimated cost in TND.
- `currency`: always `TND` in the current setup.
- `confidence_note`: Arabic note describing how reliable the estimate is.
- `safety_risk`: one of `low`, `medium`, `high`.
- `reasoning_summary`: Arabic short summary of why this repair was suggested.
- `disclaimer`: Arabic disclaimer for preliminary use only.
- `requires_on_site_inspection`: boolean saying whether a manual inspection is needed.

---

## 5) Fields the UI should display

The most useful fields for the frontend are:

- `severity_level`
- `damage_type`
- `repair_method`
- `estimated_cost_min`
- `estimated_cost_max`
- `currency`
- `time_to_repair_hours`
- `labor_hours`
- `material_list`
- `equipment_list`
- `safety_risk`
- `confidence_note`
- `reasoning_summary`
- `disclaimer`

Recommended UI formatting:

- Show `estimated_cost_min` and `estimated_cost_max` as a range.
- Show `time_to_repair_hours` as an approximate duration.
- Show `disclaimer` in a muted warning box.
- Show `confidence_note` as supporting text, not as a headline.
- Show `model_name`, `latency_ms`, and `updated_at` in a small metadata footer if you want a more transparent audit trail.
- Show `requires_on_site_inspection` as a clear badge like `يحتاج معاينة ميدانية`.

---

## 6) Suggested UI layout

The cleanest frontend layout is:

- left side: frame image and detection overlay
- right side: diagnosis panel

Diagnosis panel sections:

- Summary
- Repair plan
- Materials
- Equipment
- Cost estimate
- Time estimate
- Risk / confidence
- Disclaimer

This keeps the result easy to scan without overwhelming the user.

---

## 7) Frontend state model

Suggested states for the diagnosis action:

- `idle`
- `loading`
- `ready`
- `error`

Recommended behavior:

- `idle`: show `Analyze repair cost`
- `loading`: disable the button and show a spinner
- `ready`: render the diagnosis
- `error`: show a friendly message and allow retry

Recommended retry behavior:

- retry the `POST` request
- if the user explicitly wants a new estimate, call with `force_refresh=true`

---

## 8) React API helper example

```ts
const API_BASE = "http://localhost:8000";

export async function getFrameDiagnosis(frameId: string) {
  const res = await fetch(`${API_BASE}/api/frames/${frameId}/diagnosis`);
  if (!res.ok) {
    throw new Error(`Failed to fetch diagnosis: ${res.status}`);
  }
  return res.json();
}

export async function createFrameDiagnosis(frameId: string, forceRefresh = false) {
  const url = new URL(`${API_BASE}/api/frames/${frameId}/diagnosis`);
  if (forceRefresh) {
    url.searchParams.set("force_refresh", "true");
  }

  const res = await fetch(url.toString(), {
    method: "POST",
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Failed to create diagnosis: ${res.status}`);
  }

  return res.json();
}
```

---

## 9) React component example

```tsx
import { useEffect, useState } from "react";

type Diagnosis = {
  frame_id: string;
  damage_type: string;
  severity_level: "minor" | "moderate" | "severe";
  repair_method: string;
  material_list: string[];
  equipment_list: string[];
  labor_hours: number;
  time_to_repair_hours: number;
  estimated_cost_min: number;
  estimated_cost_max: number;
  currency: string;
  confidence_note: string;
  safety_risk: "low" | "medium" | "high";
  reasoning_summary: string;
  disclaimer: string;
  requires_on_site_inspection: boolean;
};

function DiagnosisPanel({ frameId }: { frameId: string }) {
  const [diagnosis, setDiagnosis] = useState<Diagnosis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    async function loadCachedDiagnosis() {
      try {
        const res = await fetch(`http://localhost:8000/api/frames/${frameId}/diagnosis`);
        if (!res.ok) return;
        const data = await res.json();
        if (mounted) setDiagnosis(data);
      } catch {
        // Ignore cache load errors here
      }
    }

    loadCachedDiagnosis();

    return () => {
      mounted = false;
    };
  }, [frameId]);

  async function handleAnalyze() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`http://localhost:8000/api/frames/${frameId}/diagnosis`, {
        method: "POST",
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      const data = await res.json();
      setDiagnosis(data);
    } catch (err: any) {
      setError(err?.message || "Failed to analyze frame");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <button onClick={handleAnalyze} disabled={loading}>
        {loading ? "Analyzing..." : "Analyze repair cost"}
      </button>

      {error && <p>{error}</p>}

      {diagnosis && (
        <div>
          <h3>{diagnosis.damage_type}</h3>
          <p>{diagnosis.severity_level}</p>
          <p>{diagnosis.repair_method}</p>
          <p>
            Cost: {diagnosis.estimated_cost_min} - {diagnosis.estimated_cost_max}{" "}
            {diagnosis.currency}
          </p>
        </div>
      )}
    </div>
  );
}
```

---

## 10) Error handling

The frontend should handle these common cases:

- `404`: frame not found or no diagnosis exists yet
- `502`: Gemini request failed or returned invalid output
- `503`: Gemini is not configured correctly or is temporarily unavailable

Recommended user messages:

- `404`: “No diagnosis exists for this frame yet.”
- `502`: “Analysis failed. Please try again.”
- `503`: “Diagnosis service is temporarily unavailable.”

---

## 11) Caching behavior

The backend caches diagnoses by frame and refreshes them when needed.

The frontend should:

- fetch the cached diagnosis on frame open
- only call `POST` when the user explicitly asks for analysis
- optionally offer a `Refresh estimate` button for manual recomputation

---

## 12) Notes on business meaning

This output is a preliminary repair estimate, not a final engineering report.

The frontend should phrase the result like:

- `Preliminary repair estimate`
- `Estimated repair plan`
- `Suggested maintenance action`

Avoid wording that implies:

- official inspection
- legal certification
- guaranteed actual cost

---

## 13) Recommended integration checklist

- Add a frame detail view with a diagnosis panel.
- Call `GET /api/frames/{frame_id}/diagnosis` on page load.
- If the response is `404`, show an `Analyze` button.
- Call `POST /api/frames/{frame_id}/diagnosis` when the user clicks `Analyze`.
- Render the returned estimate in Tunisian dinar.
- Show the disclaimer clearly.
- Add a retry button.
- Optionally add a `Refresh` action using `force_refresh=true`.

---

## 14) Optional future upgrade

If you want, the frontend can later support:

- batch diagnosis for many frames
- filter by severity
- sorting by estimated cost
- export to PDF or CSV
- comparison between YOLO detection and Gemini diagnosis
