"""Diagnosis HTTP adapter."""
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config import DIAGNOSIS_DEFAULT_CURRENCY
from backend.models import AuthenticatedUser, DiagnosisOut
from backend.modules.diagnoses.application.service import DiagnosisService
from backend.modules.diagnoses.infrastructure import GeminiDiagnosisProvider, MongoDiagnosisFrameRepository, MongoDiagnosisRepository
from backend.modules.identity.infrastructure.jwt import get_current_user, is_doc_owned_by_user
from backend.shared.domain.errors import ExternalServiceUnavailableError, NotFoundError

router = APIRouter(prefix="/api/frames/{frame_id}/diagnosis", tags=["Diagnosis"])


def get_diagnosis_service() -> DiagnosisService:
    return DiagnosisService(MongoDiagnosisFrameRepository(), MongoDiagnosisRepository(), GeminiDiagnosisProvider())


@router.get("", response_model=DiagnosisOut)
async def get_frame_diagnosis(frame_id: str, current_user: AuthenticatedUser = Depends(get_current_user), service: DiagnosisService = Depends(get_diagnosis_service)):
    try:
        frame = service.frame(frame_id)
        diagnosis = service.cached(frame_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")
    if not is_doc_owned_by_user(diagnosis, current_user) and diagnosis.get("user_id") is not None:
        raise HTTPException(403, "You do not have access to this diagnosis")
    return DiagnosisOut(**diagnosis)


@router.post("", response_model=DiagnosisOut)
async def create_frame_diagnosis(
    frame_id: str,
    force_refresh: bool = Query(False),
    currency: str = Query(DIAGNOSIS_DEFAULT_CURRENCY),
    region_hint: str | None = Query(None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DiagnosisService = Depends(get_diagnosis_service),
):
    try:
        frame = service.frame(frame_id)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    if not is_doc_owned_by_user(frame, current_user):
        raise HTTPException(403, "You do not have access to this frame")
    try:
        diagnosis = await service.create(frame, force_refresh=force_refresh, currency=currency, region_hint=region_hint)
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ExternalServiceUnavailableError as exc:
        raise HTTPException(503, str(exc), headers={"Retry-After": "30"}) from exc
    except RuntimeError as exc:
        raise HTTPException(503 if "GEMINI_API_KEY" in str(exc) else 502, str(exc)) from exc
    return DiagnosisOut(**diagnosis)
