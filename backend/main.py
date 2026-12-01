from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import ensure_directories, settings
from .api.routers.frames import router as frames_router
from .api.routers.health import router as health_router
from .api.routers.predict import router as predict_router
from .api.routers.stats import router as stats_router
from .api.routers.diagnoses import router as diagnoses_router
from .api.routers.camera import router as camera_router
from .api.routers.videos import router as videos_router
from .api.routers.detections import router as detections_router


logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    ensure_directories()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_, exc: RequestValidationError) -> JSONResponse:
        # Uvicorn's access log only records the status code. Logging the
        # location/message (but not the submitted values) makes 422 responses
        # actionable without exposing repair notes or other user data.
        logger.warning(
            "Request validation failed: %s",
            [{"field": error.get("loc"), "message": error.get("msg")} for error in exc.errors()],
        )
        return JSONResponse(status_code=422, content={"detail": exc.errors()})

    app.include_router(health_router)
    app.include_router(videos_router)
    app.include_router(frames_router)
    app.include_router(predict_router)
    app.include_router(stats_router)
    app.include_router(diagnoses_router)
    app.include_router(camera_router)
    app.include_router(detections_router)
    return app


app = create_app()

