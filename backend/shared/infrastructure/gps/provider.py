"""
GPS location service.
Uses Windows Location API (winsdk) as primary, IP geolocation as fallback.
"""
import asyncio
from datetime import datetime, timezone
from typing import Optional
from backend.models import GPSData

# Try to import Windows Location API via winsdk
try:
    from winsdk.windows.devices.geolocation import Geolocator, PositionStatus

    WINSDK_AVAILABLE = True
except ImportError:
    WINSDK_AVAILABLE = False

# Try IP geolocation fallback
try:
    import requests

    IPGEO_AVAILABLE = True
except ImportError:
    IPGEO_AVAILABLE = False


async def get_location_winsdk() -> Optional[GPSData]:
    """Get GPS location via Windows Location API (winsdk)."""
    if not WINSDK_AVAILABLE:
        return None
    try:
        locator = Geolocator()
        # Request a single position with a timeout
        pos = await locator.get_geoposition_async()
        coord = pos.coordinate
        return GPSData(
            lat=coord.latitude,
            lng=coord.longitude,
            alt=coord.altitude,
            accuracy=getattr(coord, "accuracy", None),
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        print(f"[GPS] WinSDK error: {e}")
        return None


def get_location_ip() -> Optional[GPSData]:
    """Fallback: get approximate location via IP geolocation."""
    if not IPGEO_AVAILABLE:
        return None
    try:
        resp = requests.get("https://ipapi.co/json/", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            return GPSData(
                lat=data.get("latitude", 0.0),
                lng=data.get("longitude", 0.0),
                alt=None,
                accuracy=None,
                timestamp=datetime.now(timezone.utc),
            )
    except Exception as e:
        print(f"[GPS] IP geolocation error: {e}")
    return None


async def get_location() -> GPSData:
    """
    Get the best available location.
    Priority: Windows Location API > IP geolocation > default (0,0).
    """
    # Try WinSDK first (async)
    loc = await get_location_winsdk()
    if loc and (loc.lat != 0 or loc.lng != 0):
        return loc

    # Fallback to IP geolocation
    loc = get_location_ip()
    if loc and (loc.lat != 0 or loc.lng != 0):
        return loc

    # Default
    return GPSData(
        lat=0.0,
        lng=0.0,
        timestamp=datetime.now(timezone.utc),
    )