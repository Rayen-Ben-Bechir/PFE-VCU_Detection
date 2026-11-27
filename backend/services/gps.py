from __future__ import annotations

from functools import lru_cache


@lru_cache(maxsize=1)
def get_server_location() -> dict[str, float]:
    try:
        import requests
        response = requests.get("https://ipapi.co/json/", timeout=3)
        response.raise_for_status()
        data = response.json()
        return {"latitude": float(data["latitude"]), "longitude": float(data["longitude"])}
    except Exception:
        return {"latitude": 0.0, "longitude": 0.0}
