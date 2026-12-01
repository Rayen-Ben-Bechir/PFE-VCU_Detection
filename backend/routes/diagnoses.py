"""
Frame diagnosis routes powered by Gemini.
"""
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config import DIAGNOSIS_DEFAULT_CURRENCY
from backend.shared.infrastructure.database import diagnoses_collection, frames_collection, validate_object_id
from backend.models import DiagnosisOut
from backend.services.diagnosis import diagnose_frame
from backend.modules.identity.infrastructure.jwt import AuthenticatedUser, get_current_user, is_doc_owned_by_user

router = APIRouter(prefix="/api/frames/{frame_id}/diagnosis", tags=["Diagnosis"])


@router.get("", response_model=DiagnosisOut)
async def get_frame_diagnosis(frame_id: str, current_user: AuthenticatedUser = Depends(get_current_user)):
    frame = frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})
    if not frame:
        raise HTTPException(404, "Frame not found")
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")

    diagnosis = diagnoses_collection().find_one({"frame_id": frame_id})
    if not diagnosis:
        raise HTTPException(404, "Diagnosis not found for this frame")
    if not is_doc_owned_by_user(diagnosis, current_user):
        if diagnosis.get("user_id") is None and is_doc_owned_by_user(frame, current_user):
            return DiagnosisOut(**diagnosis)
        raise HTTPException(403, "You do not have access to this diagnosis")

    return DiagnosisOut(**diagnosis)


@router.post("", response_model=DiagnosisOut)
async def create_frame_diagnosis(
    frame_id: str,
    force_refresh: bool = Query(False, description="Ignore the cache and recompute the diagnosis"),
    currency: str = Query(DIAGNOSIS_DEFAULT_CURRENCY, description="Currency for the cost estimate"),
    region_hint: str | None = Query(None, description="Optional country, city, or pricing region hint"),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    frame = frames_collection().find_one({"_id": validate_object_id(frame_id, "frame_id")})
    if not frame:
        raise HTTPException(404, "Frame not found")
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")

    try:
        diagnosis_doc = await diagnose_frame(
            frame,
            force_refresh=force_refresh,
            currency=currency,
            region_hint=region_hint,
        )
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(503, str(exc)) from exc
    except RuntimeError as exc:
        status_code = 503 if "GEMINI_API_KEY" in str(exc) else 502
        raise HTTPException(status_code, str(exc)) from exc

    return DiagnosisOut(**diagnosis_doc)
