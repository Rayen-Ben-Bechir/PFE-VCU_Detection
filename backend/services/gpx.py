from __future__ import annotations

from pathlib import Path

import gpxpy


def parse_gpx(path: Path) -> list[dict[str, float]]:
    with path.open("r", encoding="utf-8") as handle:
        parsed = gpxpy.parse(handle)
    points: list[dict[str, float]] = []
    for track in parsed.tracks:
        for segment in track.segments:
            for point in segment.points:
                points.append({"latitude": point.latitude, "longitude": point.longitude, "elevation": point.elevation or 0.0})
    return points


def interpolate(points: list[dict[str, float]], position: float) -> dict[str, float] | None:
    if not points:
        return None
    index = min(len(points) - 1, max(0, round(position * (len(points) - 1))))
    return points[index]
