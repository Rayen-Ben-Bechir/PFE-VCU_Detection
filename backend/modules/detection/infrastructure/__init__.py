"""YOLO implementation adapter."""
from backend.modules.detection.infrastructure.yolo import YoloDetectionEngine
from backend.modules.detection.infrastructure.maintenance_mongo import MongoMaintenanceRepository

__all__ = ["YoloDetectionEngine", "MongoMaintenanceRepository"]

__all__ = ["YoloDetectionEngine"]
