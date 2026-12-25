# gps.py
# Handles GPS reading and reverse geocoding

class GPSManager:
    def __init__(self, uart=None):
        self.uart = uart
        # Initialize GPS hardware here if needed

    def get_coords(self):
        # Return (lat, lon) tuple or None
        return None

    def reverse_geocode(self, lat, lon, requests):
        # Use an API to get location name from coords
        # Example: Nominatim or Google Maps API
        return "Unknown Location"
