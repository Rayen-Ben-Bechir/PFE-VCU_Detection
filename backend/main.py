from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import ensure_directories, settings
from .routes.frames import router as frames_router
from .routes.health import router as health_router
from .routes.predict import router as predict_router
from .routes.stats import router as stats_router
from .routes.diagnoses import router as diagnoses_router
from .routes.camera import router as camera_router
from .routes.videos import router as videos_router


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
    app.include_router(health_router)
    app.include_router(videos_router)
    app.include_router(frames_router)
    app.include_router(predict_router)
    app.include_router(stats_router)
    app.include_router(diagnoses_router)
    app.include_router(camera_router)
    return app


app = create_app()

