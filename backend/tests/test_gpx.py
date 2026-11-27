import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from backend.services.gpx import parse_gpx_points, get_gps_for_frame
from backend.models import GPSData


class GpxServiceTests(unittest.TestCase):
    def test_parse_gpx_points(self):
        gpx_xml = """<?xml version=\"1.0\" encoding=\"UTF-8\"?>
        <gpx version=\"1.1\" creator=\"test\">
          <trk>
            <name>Demo Track</name>
            <trkseg>
              <trkpt lat=\"10.0\" lon=\"20.0\"><ele>1.0</ele><time>2024-01-01T00:00:00Z</time></trkpt>
              <trkpt lat=\"10.5\" lon=\"20.5\"><ele>2.0</ele><time>2024-01-01T00:00:02Z</time></trkpt>
            </trkseg>
          </trk>
        </gpx>"""

        with tempfile.NamedTemporaryFile("w", suffix=".gpx", delete=False) as handle:
            handle.write(gpx_xml)
            temp_path = handle.name

        try:
            points = parse_gpx_points(Path(temp_path))
            self.assertEqual(len(points), 2)
            self.assertAlmostEqual(points[0].lat, 10.0)
            self.assertAlmostEqual(points[0].lng, 20.0)
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_interpolate_gps_for_frame_with_gpsdata_objects(self):
        """Regression: GPSData objects (from parse_gpx_points) should work with get_gps_for_frame."""
        points = [
            GPSData(lat=10.0, lng=20.0, alt=1.0, accuracy=None, timestamp=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)),
            GPSData(lat=10.5, lng=20.5, alt=2.0, accuracy=None, timestamp=datetime(2024, 1, 1, 0, 0, 2, tzinfo=timezone.utc)),
        ]

        gps = get_gps_for_frame(points, frame_number=1, total_frames=3, fps=1.0)
        self.assertAlmostEqual(gps.lat, 10.25)
        self.assertAlmostEqual(gps.lng, 20.25)

    def test_proportional_mapping_spans_full_gpx_track(self):
        """Frame 0 should use the first point and the last frame should use the last point."""
        points = [
            GPSData(lat=10.0, lng=20.0, alt=1.0, accuracy=None, timestamp=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)),
            GPSData(lat=11.0, lng=21.0, alt=2.0, accuracy=None, timestamp=datetime(2024, 1, 1, 0, 0, 5, tzinfo=timezone.utc)),
            GPSData(lat=12.0, lng=22.0, alt=3.0, accuracy=None, timestamp=datetime(2024, 1, 1, 0, 0, 10, tzinfo=timezone.utc)),
        ]

        first = get_gps_for_frame(points, frame_number=0, total_frames=3, fps=1.0)
        middle = get_gps_for_frame(points, frame_number=1, total_frames=3, fps=1.0)
        last = get_gps_for_frame(points, frame_number=2, total_frames=3, fps=1.0)

        self.assertAlmostEqual(first.lat, 10.0)
        self.assertAlmostEqual(last.lat, 12.0)
        self.assertAlmostEqual(middle.lat, 11.0)


if __name__ == "__main__":
    unittest.main()
