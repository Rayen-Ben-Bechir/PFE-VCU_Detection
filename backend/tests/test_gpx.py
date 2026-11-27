from backend.services.gpx import interpolate


def test_gpx_interpolation_selects_track_position():
    points = [
        {"latitude": 36.8, "longitude": 10.1, "elevation": 0.0},
        {"latitude": 36.9, "longitude": 10.2, "elevation": 0.0},
    ]
    assert interpolate(points, 0) == points[0]
    assert interpolate(points, 1) == points[1]
