from backend.api.routers import detections
from backend.models import DetectionBox, RepairUpdate
from backend.services.auth import User
from backend.store import MemoryStore


def _frame(store: MemoryStore):
    video = store.create_video("route.mp4", "route.mp4", user_id="worker-1")
    return store.create_frame(
        video_id=video.video_id,
        frame_number=1,
        image_path="frame.jpg",
        annotated_image_path="annotated.jpg",
        gps={"latitude": 36.8065, "longitude": 10.1815},
        detections=[DetectionBox(class_id=0, class_name="stop", confidence=0.88, x1=0, y1=0, x2=1, y2=1)],
    )


def test_map_normalizes_gps_and_filters_repair_status(monkeypatch):
    store = MemoryStore()
    frame = _frame(store)
    monkeypatch.setattr(detections, "store", store)
    result = detections.map_detections(10, 36, 11, 37, user=User(user_id="worker-1"))
    assert result["items"][0]["gps"] == {"lat": 36.8065, "lng": 10.1815}
    assert result["items"][0]["repair_status"] == "unrepaired"

    detections.update_repair(frame.frame_id, RepairUpdate(repair_status="repaired"), User(user_id="worker-1"))
    result = detections.map_detections(10, 36, 11, 37, repair_status="repaired", user=User(user_id="worker-1"))
    assert [item["id"] for item in result["items"]] == [frame.frame_id]
    assert store.get_repair(frame.frame_id)["repaired_by"] == "worker-1"


def test_detail_contains_secure_image_path_and_repair(monkeypatch):
    store = MemoryStore()
    frame = _frame(store)
    monkeypatch.setattr(detections, "store", store)
    detail = detections.detection_detail(frame.frame_id, User(user_id="worker-1"))
    assert detail["image_url"] == f"/api/frames/{frame.frame_id}/image"
    assert detail["confidence"] == 0.88
    assert detail["repair_status"] == "unrepaired"


def test_repair_patch_accepts_a_partial_update(monkeypatch):
    store = MemoryStore()
    frame = _frame(store)
    monkeypatch.setattr(detections, "store", store)

    result = detections.update_repair(
        frame.frame_id,
        RepairUpdate(notes="Replace faded sign face", actual_cost=125.0),
        User(user_id="worker-1"),
    )

    assert result["notes"] == "Replace faded sign face"
    assert result["actual_cost"] == 125.0
    assert "repair_status" not in result
