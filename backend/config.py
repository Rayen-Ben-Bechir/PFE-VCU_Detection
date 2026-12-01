from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")
os.environ.setdefault("YOLO_CONFIG_DIR", str(ROOT_DIR / "Ultralytics"))
UPLOADS_DIR = ROOT_DIR / "uploads"
RUNS_DIR = ROOT_DIR / "runs"
FRAMES_DIR = RUNS_DIR / "detect" / "frames_db"
MODELS_DIR = ROOT_DIR


@dataclass(frozen=True)
class Settings:
    mongo_uri: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    mongo_db: str = os.getenv("MONGODB_DB", "street_signs")
    detect_model: Path = Path(os.getenv("DETECT_MODEL", str(ROOT_DIR / "yolo26n.pt")))
    classify_model: Path = Path(os.getenv("CLASSIFY_MODEL", str(ROOT_DIR / "yolov8n-cls.pt")))
    confidence_threshold: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.25"))
    iou_threshold: float = float(os.getenv("IOU_THRESHOLD", "0.7"))
    image_size: int = int(os.getenv("IMAGE_SIZE", "640"))
    sample_every_sec: float = float(os.getenv("SAMPLE_EVERY_SEC", "1.0"))
    device: str = os.getenv("DEVICE", "cpu")
    auth_jwt_secret: str = os.getenv("AUTH_JWT_SECRET", "dev-secret")
    auth_jwt_algorithm: str = os.getenv("AUTH_JWT_ALGORITHM", "HS256")
    auth_required: bool = os.getenv("AUTH_REQUIRED", "false").lower() == "true"
    auth_admin_roles: tuple[str, ...] = tuple(
        role.strip().lower()
        for role in os.getenv("AUTH_ADMIN_ROLES", "admin,administrator,superadmin,super_admin").split(",")
        if role.strip()
    )
    diagnosis_default_currency: str = os.getenv("DIAGNOSIS_DEFAULT_CURRENCY", "TND")
    diagnosis_default_region_hint: str = os.getenv("DIAGNOSIS_DEFAULT_REGION_HINT", "Tunisia")
    cors_origins: tuple[str, ...] = tuple(filter(None, os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")))
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "2048"))
    app_name: str = os.getenv("APP_NAME", "street-signs-detection")


settings = Settings()

DEFAULT_CLASS_NAMES = [
    "Att-STOP",
    "Att-cedez le passage",
    "Att-danger",
    "Att-eboulement",
    "Att-intersection ou vous etes prioritaire",
    "Att-passage animaux sauvages",
    "Att-passage enfants",
    "Att-passage pietons",
    "Att-ralentisseurs",
    "Att-rond point",
    "Att-route a double voie",
    "Att-route glissante",
    "Att-route prioritaire",
    "Att-succession de virages",
    "Att-travaux",
    "Att-virage a droite",
    "Att-virage a gauche",
    "Indic-autoroute",
    "Indic-circulation a sens unique",
    "Indic-parking",
    "Indic-passage pietons",
    "Indic-station bus",
    "Inter-arret et stationnement",
    "Inter-de depasser",
    "Inter-de faire demi-tour",
    "Inter-de tourner a droite",
    "Inter-de tourner a gauche",
    "Inter-sens",
    "Inter-stationnement",
    "Inter-vitesse limitee a -100km-h-",
    "Inter-vitesse limitee a -120km-h-",
    "Inter-vitesse limitee a -20km-h-",
    "Inter-vitesse limitee a -30km-h-",
    "Inter-vitesse limitee a -40km-h-",
    "Inter-vitesse limitee a -50km-h-",
    "Inter-vitesse limitee a -60km-h-",
    "Inter-vitesse limitee a -80km-h-",
    "Oblig-continuez a droite",
    "Oblig-continuez a gauche",
    "Oblig-continuez tout droit",
    "Oblig-continuez tout droit ou tournez a droite",
    "Oblig-continuez tout droit ou tournez a gauche",
    "Oblig-tournez a droite",
    "Oblig-tournez a gauche",
    "Oblig-tournez le rond point",
]


def ensure_directories() -> None:
    for path in (UPLOADS_DIR, RUNS_DIR, FRAMES_DIR):
        path.mkdir(parents=True, exist_ok=True)

