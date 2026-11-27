import unittest
from datetime import datetime, timezone

from bson import ObjectId

from backend.models import FrameListItem


class FrameListItemTests(unittest.TestCase):
    def test_list_item_exposes_highest_detection_confidence(self):
        item = FrameListItem(
            _id=ObjectId(),
            detections=[
                {"class_name": "pothole", "confidence": 0.61},
                {"class_name": "crack", "confidence": 0.92},
                {"class_name": "pothole", "confidence": 0.74},
            ],
            created_at=datetime.now(timezone.utc),
        )

        self.assertEqual(item.detection_count, 3)
        self.assertEqual(item.classes_found, ["pothole", "crack"])
        self.assertEqual(item.confidence, 0.92)

    def test_list_item_without_detections_has_zero_confidence(self):
        item = FrameListItem(_id=ObjectId())

        self.assertEqual(item.detection_count, 0)
        self.assertEqual(item.classes_found, [])
        self.assertEqual(item.confidence, 0.0)


if __name__ == "__main__":
    unittest.main()
