"""
Central configuration for the Road Damage Detection backend.
"""
import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(BASE_DIR / ".env")

# YOLO model
MODEL_PATH = BASE_DIR / "runs" / "detect" / "road_damage_v1" / "weights" / "best.pt"

# Uploaded videos
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Filtered frames output
FRAMES_DB_DIR = BASE_DIR / "runs" / "detect" / "frames_db"
FRAMES_DB_DIR.mkdir(parents=True, exist_ok=True)

# Model inference
CONFIDENCE_THRESHOLD = 0.25
IMAGE_SIZE = 640
DEVICE = "cpu"  # or "cuda:0" if GPU available
VID_STRIDE = 25  # process every 25th frame for video uploads

# Frame filtering
ROAD_THRESHOLD = 0.6       # keep lower 40% of image (road area)
SIDE_MARGIN = 0.1          # avoid far left/right edges
TOP_MARGIN = 0.15          # avoid sky/trees
MAX_VALID_DETECTIONS = 3   # max valid detections to keep a frame

# MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "road_damage")

# HTTP/security.  Production deployments must set explicit origins; local
# frontend defaults are intentionally limited rather than allowing every site.
_cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
CORS_ORIGINS = tuple(origin.strip() for origin in _cors_origins.split(",") if origin.strip())

# JWT auth shared with the auth backend
AUTH_JWT_SECRET = (
    os.getenv("AUTH_JWT_SECRET", "")
    or os.getenv("JWT_SECRET", "")
    or os.getenv("ACCESS_TOKEN_SECRET", "")
    or os.getenv("JWT_ACCESS_TOKEN_SECRET", "")
)
AUTH_JWT_PUBLIC_KEY = os.getenv("AUTH_JWT_PUBLIC_KEY", "")
AUTH_JWT_ALGORITHM = os.getenv("AUTH_JWT_ALGORITHM", "HS256")
AUTH_JWT_AUDIENCE = os.getenv("AUTH_JWT_AUDIENCE", "").strip() or None
AUTH_JWT_ISSUER = os.getenv("AUTH_JWT_ISSUER", "").strip() or None
AUTH_ADMIN_ROLES = tuple(
    role.strip().lower()
    for role in os.getenv("AUTH_ADMIN_ROLES", "admin,superadmin").split(",")
    if role.strip()
)

# Gemini / diagnosis
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
# A stable, lower-cost multimodal model used only when the primary returns a
# transient 5xx capacity error. Set to an empty value to disable fallback.
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()
DIAGNOSIS_PROMPT_VERSION = os.getenv("DIAGNOSIS_PROMPT_VERSION", "v1")
DIAGNOSIS_CACHE_TTL_HOURS = int(os.getenv("DIAGNOSIS_CACHE_TTL_HOURS", "168"))
DIAGNOSIS_DEFAULT_CURRENCY = os.getenv("DIAGNOSIS_DEFAULT_CURRENCY", "TND")
DIAGNOSIS_DEFAULT_REGION_HINT = os.getenv("DIAGNOSIS_DEFAULT_REGION_HINT", "Tunisia").strip() or "Tunisia"

# Server
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# Class names
CLASS_NAMES = {0: "pothole", 1: "crack", 2: "manhole"}
