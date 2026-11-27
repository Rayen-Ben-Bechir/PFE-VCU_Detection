# Try reading Windows Location API
try:
    from winrt.windows.devices.geolocation import Geolocator
    import asyncio
    
    async def get_location():
        locator = Geolocator()
        pos = await locator.get_geoposition_async()
        coord = pos.coordinate
        return {
            "lat": coord.latitude,
            "lng": coord.longitude,
            "alt": coord.altitude,
            "accuracy": coord.accuracy
        }
    
    print(asyncio.run(get_location()))
except Exception as e:
    print(f"No GPS available: {e}")