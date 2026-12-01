from datetime import datetime, timedelta, timezone

from backend.models import DiagnosisOut
from backend.api.routers import diagnoses
from backend.services.auth import User
from backend.services.diagnosis import _is_fresh
from backend.store import MemoryStore


def test_condition_and_camera_records_persist_in_store():
    store = MemoryStore()
    session = store.create_session("user-1")
    camera_frame = store.save_camera_frame(session["session_id"], "frame.jpg", 1, [], {"latitude": 36.8, "longitude": 10.1})
    assert len(store.list_camera_frames(session["session_id"])) == 1
    assert store.get_camera_frame(camera_frame["frame_id"])["image_path"] == "frame.jpg"

    diagnosis = DiagnosisOut(frame_id="frame-1", status="completed", condition="good", condition_percentages={"good": 90, "damaged": 10}, disclaimer="test", created_at=datetime.now(timezone.utc))
    store.save_diagnosis(diagnosis)
    assert store.get_diagnosis("frame-1").condition == "good"


def test_live_camera_frame_is_available_to_diagnosis(monkeypatch):
    memory_store = MemoryStore()
    session = memory_store.create_session("user-1")
    camera_frame = memory_store.save_camera_frame(
        session["session_id"], "frame.jpg", 1,
        [{"class_id": 0, "class_name": "Att-STOP", "confidence": 0.9, "x1": 1, "y1": 2, "x2": 3, "y2": 4}],
    )
    monkeypatch.setattr(diagnoses, "store", memory_store)

    frame = diagnoses._authorized_frame(camera_frame["frame_id"], User(user_id="user-1"))

    assert frame.session_id == session["session_id"]
    assert frame.detections[0].class_name == "Att-STOP"


def test_diagnosis_cache_accepts_mongodb_naive_utc_timestamps():
    assert _is_fresh(datetime.now(), max_age=timedelta(hours=168))
    assert not _is_fresh(datetime.now() - timedelta(days=8), max_age=timedelta(hours=168))
