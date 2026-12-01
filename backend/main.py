"""
FastAPI application entry point - Road Damage Detection API.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import CORS_ORIGINS, HOST, PORT
from backend.shared.infrastructure.database import close_connection, ensure_indexes, get_client
from backend.services.predictor import get_model

from backend.api.routers import analytics, camera, detections, diagnoses, frames, predict, videos


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_model()
    client = get_client()
    client.admin.command("ping")
    ensure_indexes()
    print(f"MongoDB connected - {HOST}:{PORT}")
    print("YOLO model loaded")
    yield
    close_connection()
    print("MongoDB connection closed")


app = FastAPI(
    title="Road Damage Detection API",
    description="Backend for road damage detection using YOLO, with GPS tagging, live camera feed, and video upload support.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(predict.router)
app.include_router(frames.router)
app.include_router(detections.router)
app.include_router(diagnoses.router)
app.include_router(analytics.router)
app.include_router(camera.router)


@app.get("/")
async def root():
    return {
        "app": "Road Damage Detection API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Operations"])
async def health():
    """Liveness probe: the API process is accepting requests."""
    return {"status": "ok"}


@app.get("/ready", tags=["Operations"])
async def readiness():
    """Readiness probe: verify that the configured MongoDB is reachable."""
    get_client().admin.command("ping")
    return {"status": "ready"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=True)
