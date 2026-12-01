from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi.encoders import jsonable_encoder
import numpy as np

from backend.api.routers.camera import _websocket_credentials
from backend.models import FrameOut
from backend.services.annotation import annotate_detections


def test_live_frame_result_encodes_saved_frame_datetime() -> None:
    """Detected live frames must be safe to pass to WebSocket.send_json."""
    message = {
        "type": "frame_result",
        "saved_frame": {
            "frame_id": "frame-1",
            "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        },
    }

    encoded = jsonable_encoder(message)

    assert encoded["saved_frame"]["created_at"] == "2026-01-01T00:00:00+00:00"


def test_annotate_detections_draws_live_camera_box() -> None:
    image = np.zeros((100, 100, 3), dtype=np.uint8)

    annotated = annotate_detections(image, [{
        "class_name": "Att-STOP", "confidence": 0.9,
        "x1": 20.0, "y1": 30.0, "x2": 80.0, "y2": 90.0,
    }])

    assert np.any(annotated != image)


def test_live_frame_detail_accepts_persisted_gps_metadata() -> None:
    """Camera GPS from existing Mongo records must not make frame details 500."""
    frame = FrameOut(
        frame_id="frame-1",
        video_id="camera:session-1",
        session_id="session-1",
        frame_number=1,
        image_path="frame.jpg",
        annotated_image_path="frame.jpg",
        created_at=datetime(2026, 11, 27, tzinfo=timezone.utc),
        gps={
            "latitude": 36.8065,
            "longitude": 10.1815,
            "alt": None,
            "timestamp": "2026-11-27T13:33:23.327Z",
        },
    )

    assert frame.gps is not None
    assert frame.gps["alt"] is None
    assert frame.gps["timestamp"] == "2026-11-27T13:33:23.327Z"


def test_websocket_credentials_accept_browser_jwt_subprotocol() -> None:
    websocket = SimpleNamespace(headers={}, scope={"subprotocols": ["jwt", "access-token"]})

    assert _websocket_credentials(websocket) == ("access-token", "jwt")


def test_websocket_credentials_accept_authorization_header() -> None:
    websocket = SimpleNamespace(headers={"authorization": "Bearer access-token"}, scope={"subprotocols": []})

    assert _websocket_credentials(websocket) == ("access-token", None)
