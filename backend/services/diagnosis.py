"""
Gemini-powered frame diagnosis service.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import perf_counter
from typing import Optional

import cv2
from google import genai
from google.genai import types
from google.genai import errors as genai_errors
from pydantic import ValidationError

from backend.config import (
    DIAGNOSIS_CACHE_TTL_HOURS,
    DIAGNOSIS_DEFAULT_CURRENCY,
    DIAGNOSIS_DEFAULT_REGION_HINT,
    DIAGNOSIS_PROMPT_VERSION,
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODEL,
    GEMINI_MODEL,
)
from backend.shared.infrastructure.database import diagnoses_collection
from backend.models import DiagnosisAnalysis

_client: Optional[genai.Client] = None


def get_gemini_client() -> genai.Client:
    global _client
    if _client is None:
        if not GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to your environment before calling diagnosis."
            )
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def compute_image_hash(image_path: str) -> str:
    digest = hashlib.sha256()
    with open(image_path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _load_image_shape(image_path: str) -> tuple[int, int]:
    image = cv2.imread(image_path)
    if image is None:
        raise FileNotFoundError(f"Unable to read image: {image_path}")
    height, width = image.shape[:2]
    return width, height


def build_detection_context(frame_doc: dict) -> dict:
    width, height = _load_image_shape(frame_doc["image_path"])
    detections = []

    for detection in frame_doc.get("detections", []):
        x1 = float(detection["x1"])
        y1 = float(detection["y1"])
        x2 = float(detection["x2"])
        y2 = float(detection["y2"])
        bbox_area_pct = round(((x2 - x1) * (y2 - y1) / max(width * height, 1)) * 100.0, 2)
        detections.append(
            {
                "class_id": detection["class_id"],
                "class_name": detection["class_name"],
                "confidence": round(float(detection["confidence"]), 4),
                "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                "bbox_area_percent": bbox_area_pct,
            }
        )

    gps = frame_doc.get("gps") or {}
    gps_timestamp = gps.get("timestamp")
    if isinstance(gps_timestamp, datetime):
        gps_timestamp = gps_timestamp.isoformat()

    frame_timestamp = frame_doc.get("created_at")
    if isinstance(frame_timestamp, datetime):
        frame_timestamp = frame_timestamp.isoformat()

    return {
        "image_width": width,
        "image_height": height,
        "detections": detections,
        "gps": {
            "lat": gps.get("lat"),
            "lng": gps.get("lng"),
            "alt": gps.get("alt"),
            "accuracy": gps.get("accuracy"),
            "timestamp": gps_timestamp,
        },
        "frame_timestamp": frame_timestamp,
    }


def build_prompt(
    frame_doc: dict,
    context: dict,
    currency: str,
    region_hint: Optional[str],
) -> str:
    road_type = frame_doc.get("road_type") or "unknown"
    effective_region = region_hint or DIAGNOSIS_DEFAULT_REGION_HINT or "unspecified region"

    return (
        "أنت تساعد في إعداد تقدير أولي لإصلاح ضرر في الطريق اعتمادًا على إطار واحد فقط.\n"
        "أعد JSON فقط، بدون Markdown وبدون أي شرح خارج البنية المطلوبة.\n"
        "استخدم الصورة ومعلومات الاكتشاف معًا، ولا تفترض دقة هندسية نهائية.\n"
        "إذا كانت الصورة غير واضحة أو كان الضرر غير مكتمل، وسّع نطاق التكلفة واجعل requires_on_site_inspection = true.\n"
        f"يجب أن تكون كل التكاليف بعملة {currency} وأن تعكس تقديرًا محليًا تقريبيًا لمنطقة {effective_region}.\n"
        "هذا تقدير أولي فقط، وليس فحصًا نهائيًا أو عرض سعر أو شهادة سلامة.\n"
        "اكتب كل الحقول النصية الموجهة للمستخدم باللغة العربية الفصحى.\n"
        "استثنِ فقط القيم الثابتة للحقول التالية، ويجب أن تبقى كما هي بالإنجليزية: severity_level و safety_risk.\n\n"
        f"frame_id: {frame_doc.get('_id')}\n"
        f"video_id: {frame_doc.get('video_id')}\n"
        f"frame_number: {frame_doc.get('frame_number')}\n"
        f"road_type: {road_type}\n"
        f"frame_timestamp: {context['frame_timestamp']}\n"
        f"gps: {json.dumps(context['gps'], ensure_ascii=True)}\n"
        f"detections: {json.dumps(context['detections'], ensure_ascii=True)}\n\n"
        "ركّز على نوع الضرر المحتمل، طريقة الإصلاح، المواد، المعدات، زمن العمل، الزمن الإجمالي للإصلاح، ونطاق تكلفة واقعي.\n"
        "إذا لم يكن هناك ضرر قابل للإصلاح واضح مثل حفرة أو تشقق، فاذكر ذلك بوضوح في reasoning_summary واجعل التقدير محافظًا."
    )


async def diagnose_frame(
    frame_doc: dict,
    *,
    force_refresh: bool = False,
    currency: str = DIAGNOSIS_DEFAULT_CURRENCY,
    region_hint: Optional[str] = None,
) -> dict:
    frame_id = str(frame_doc["_id"])
    image_hash = compute_image_hash(frame_doc["image_path"])
    now = datetime.now(timezone.utc)
    existing = diagnoses_collection().find_one({"frame_id": frame_id})

    if existing and not force_refresh:
        expires_at = _as_utc(existing.get("expires_at"))
        if (
            existing.get("image_hash") == image_hash
            and existing.get("prompt_version") == DIAGNOSIS_PROMPT_VERSION
            and existing.get("model_name") in {GEMINI_MODEL, GEMINI_FALLBACK_MODEL}
            and expires_at
            and expires_at > now
        ):
            return existing

    return await asyncio.to_thread(
        _run_diagnosis,
        frame_doc,
        frame_id,
        image_hash,
        currency,
        region_hint,
        existing,
        now,
    )


def _run_diagnosis(
    frame_doc: dict,
    frame_id: str,
    image_hash: str,
    currency: str,
    region_hint: Optional[str],
    existing: Optional[dict],
    now: datetime,
) -> dict:
    image_path = frame_doc["image_path"]
    if not Path(image_path).exists():
        raise FileNotFoundError(f"Frame image not found: {image_path}")

    context = build_detection_context(frame_doc)
    prompt = build_prompt(frame_doc, context, currency, region_hint)
    image_bytes = Path(image_path).read_bytes()

    client = get_gemini_client()
    started = perf_counter()
    response, model_name = _generate_with_fallback(client, prompt, image_bytes)
    latency_ms = int((perf_counter() - started) * 1000)

    try:
        if getattr(response, "parsed", None) is not None:
            diagnosis = response.parsed
        else:
            if not response.text:
                raise RuntimeError("Gemini returned an empty response")
            diagnosis = DiagnosisAnalysis.model_validate_json(response.text)
    except ValidationError as exc:
        raise RuntimeError(f"Gemini response did not match the diagnosis schema: {exc}") from exc

    usage = response.usage_metadata
    token_usage = {}
    if usage is not None:
        token_usage = {
            "prompt_token_count": int(getattr(usage, "prompt_token_count", 0) or 0),
            "candidates_token_count": int(getattr(usage, "candidates_token_count", 0) or 0),
            "total_token_count": int(getattr(usage, "total_token_count", 0) or 0),
        }

    expires_at = now + timedelta(hours=DIAGNOSIS_CACHE_TTL_HOURS)
    record = {
        "frame_id": frame_id,
        "user_id": frame_doc.get("user_id"),
        "user_name": frame_doc.get("user_name"),
        "user_email": frame_doc.get("user_email"),
        "user_role": frame_doc.get("user_role"),
        "image_path": image_path,
        "image_hash": image_hash,
        "model_name": model_name,
        "model_version": getattr(response, "model_version", None),
        "prompt_version": DIAGNOSIS_PROMPT_VERSION,
        "region_hint": region_hint,
        "status": "completed",
        "latency_ms": latency_ms,
        "token_usage": token_usage,
        "expires_at": expires_at,
        "updated_at": now,
        **diagnosis.model_dump(),
    }

    if existing and existing.get("created_at"):
        record["created_at"] = existing["created_at"]
    else:
        record["created_at"] = now

    diagnoses_collection().update_one(
        {"frame_id": frame_id},
        {
            "$set": {
                key: value
                for key, value in record.items()
                if key not in {"_id", "created_at"}
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )

    stored = diagnoses_collection().find_one({"frame_id": frame_id})
    return stored or record


def _generate_with_fallback(
    client: genai.Client,
    prompt: str,
    image_bytes: bytes,
) -> tuple[object, str]:
    """Generate a diagnosis, using the configured fallback only for 5xx errors."""
    models = [GEMINI_MODEL]
    if GEMINI_FALLBACK_MODEL and GEMINI_FALLBACK_MODEL != GEMINI_MODEL:
        models.append(GEMINI_FALLBACK_MODEL)

    last_error: genai_errors.ServerError | None = None
    for model_name in models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    prompt,
                    types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=DiagnosisAnalysis,
                ),
            )
            return response, model_name
        except genai_errors.ServerError as exc:
            last_error = exc

    assert last_error is not None
    raise last_error
