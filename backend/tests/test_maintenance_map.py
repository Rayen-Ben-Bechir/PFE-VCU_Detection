import unittest
from datetime import datetime, timezone

from bson import ObjectId
from pydantic import ValidationError

from backend.api.routers.detections import _map_item, _map_query
from backend.api.schemas.detections import RepairUpdate
from backend.models import AuthenticatedUser


class MaintenanceMapTests(unittest.TestCase):
    def setUp(self):
        self.user = AuthenticatedUser(user_id="user-1")

    def test_map_item_uses_best_matching_detection(self):
        frame = {
            "_id": ObjectId(),
            "gps": {"lat": 36.8065, "lng": 10.1815},
            "detections": [
                {"class_name": "pothole", "confidence": 0.61},
                {"class_name": "crack", "confidence": 0.93},
                {"class_name": "pothole", "confidence": 0.81},
            ],
            "created_at": datetime.now(timezone.utc),
        }
        item = _map_item(frame, "pothole")
        self.assertEqual(item.class_name, "pothole")
        self.assertEqual(item.confidence, 0.81)
        self.assertEqual(item.repair_status, "unrepaired")

    def test_unrepaired_query_includes_legacy_frames_and_scopes_to_owner(self):
        query = _map_query(10, 36, 11, 37, None, "unrepaired", self.user)
        self.assertEqual(query["user_id"], "user-1")
        self.assertEqual(query["$or"], [
            {"repair_status": "unrepaired"},
            {"repair_status": {"$exists": False}},
        ])

    def test_repaired_repair_needs_timestamp(self):
        with self.assertRaises(ValidationError):
            RepairUpdate(repair_status="repaired")

        repair = RepairUpdate(repair_status="repaired", repaired_at="2026-12-01T10:00:00Z")
        self.assertEqual(repair.repair_status, "repaired")


if __name__ == "__main__":
    unittest.main()
