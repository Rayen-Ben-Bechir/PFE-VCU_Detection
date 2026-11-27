"""
FastAPI application entry point - Road Damage Detection API.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import HOST, PORT
from backend.database import get_client, close_connection
from backend.services.predictor import get_model

from backend.routes import videos, predict, frames, stats, camera, diagnoses


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_model()
    client = get_client()
    client.admin.command("ping")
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
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(predict.router)
app.include_router(frames.router)
app.include_router(diagnoses.router)
app.include_router(stats.router)
app.include_router(camera.router)


@app.get("/")
async def root():
    return {
        "app": "Road Damage Detection API",
        "version": "1.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=True)
