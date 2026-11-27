"""Helpers to parse GPX tracks and assign them to video frames."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import gpxpy

from backend.models import GPSData


def _normalize_point(point: object) -> tuple[float, float, float, Optional[datetime]]:
    """Normalize a GPX point from tuples, lists, or GPSData objects."""
    if isinstance(point, GPSData):
        return point.lat, point.lng, point.alt or 0.0, point.timestamp
    if isinstance(point, (tuple, list)):
        if len(point) == 4:
            lat, lng, alt, ts = point
            return float(lat), float(lng), float(alt), ts
        if len(point) == 3:
            lat, lng, alt = point
            return float(lat), float(lng), float(alt), None
    raise TypeError(f"Unsupported GPX point type: {type(point)!r}")


def parse_gpx_points(gpx_path: Path) -> list[GPSData]:
    """Parse a GPX file into a list of GPSData points."""
    if not gpx_path.exists():
        raise FileNotFoundError(f"GPX file not found: {gpx_path}")

    with gpx_path.open("r", encoding="utf-8") as handle:
        gpx = gpxpy.parse(handle)

    points: list[GPSData] = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                points.append(
                    GPSData(
                        lat=point.latitude,
                        lng=point.longitude,
                        alt=point.elevation or 0.0,
                        timestamp=point.time,
                    )
                )

    return points


def get_gps_for_frame(
    points: list[object],
    *,
    frame_number: int,
    total_frames: int,
    fps: float,
    start_time: Optional[datetime] = None,
) -> GPSData:
    """Estimate a GPS point for a video frame using proportional GPX interpolation."""
    if not points:
        return GPSData(lat=0.0, lng=0.0, timestamp=datetime.now(timezone.utc))

    norm_points = [_normalize_point(point) for point in points]

    if total_frames <= 1 or fps <= 0:
        lat, lng, alt, ts = norm_points[0]
        return GPSData(lat=lat, lng=lng, alt=alt, timestamp=ts)

    if len(norm_points) == 1:
        lat, lng, alt, ts = norm_points[0]
        return GPSData(lat=lat, lng=lng, alt=alt, timestamp=ts)

    ratio = frame_number / max(total_frames - 1, 1)
    ratio = max(0.0, min(1.0, ratio))
    target_index = min(int(ratio * (len(norm_points) - 1)), len(norm_points) - 1)

    if target_index >= len(norm_points) - 1:
        lat, lng, alt, ts = norm_points[-1]
        return GPSData(lat=lat, lng=lng, alt=alt, timestamp=ts)

    start = norm_points[target_index]
    end = norm_points[target_index + 1]
    step_ratio = ratio - (target_index / max(len(norm_points) - 1, 1))
    lat = start[0] + (end[0] - start[0]) * step_ratio
    lng = start[1] + (end[1] - start[1]) * step_ratio
    alt = start[2] + (end[2] - start[2]) * step_ratio
    ts = start[3] or end[3]
    return GPSData(lat=lat, lng=lng, alt=alt, timestamp=ts)
