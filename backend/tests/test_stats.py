from backend.api.routers import stats
from backend.models import DetectionBox
from backend.services.auth import User
from backend.store import MemoryStore


def _add_detection(store: MemoryStore, user_id: str, class_name: str) -> None:
    video = store.create_video(f"{user_id}.mp4", f"{user_id}.mp4", user_id=user_id)
    store.create_frame(
        video_id=video.video_id,
        frame_number=1,
        image_path="frame.jpg",
        annotated_image_path="annotated.jpg",
        detections=[DetectionBox(class_id=0, class_name=class_name, confidence=0.9, x1=0, y1=0, x2=1, y2=1)],
    )


def test_controller_statistics_are_limited_to_the_authenticated_owner(monkeypatch):
    store = MemoryStore()
    _add_detection(store, "controller-a", "stop")
    _add_detection(store, "controller-b", "yield")
    monkeypatch.setattr(stats, "store", store)

    user = User(user_id="controller-a")

    assert stats.dashboard(user).model_dump() == {"videos": 1, "frames": 1, "detections": 1, "classes": {"stop": 1}}
    assert stats.by_class(user) == {"stop": 1}
    assert stats.user_summary("controller-a", user)["classes"] == {"stop": 1}


def test_admin_statistics_remain_global(monkeypatch):
    store = MemoryStore()
    _add_detection(store, "controller-a", "stop")
    _add_detection(store, "controller-b", "yield")
    monkeypatch.setattr(stats, "store", store)

    assert stats.dashboard(User(user_id="admin", role="admin", roles=("admin",))).detections == 2
