# icon_manager.py
# Handles weather icon loading/display
import displayio
import adafruit_imageload

class IconManager:
    def __init__(self):
        # Map OpenWeatherMap icon codes to icon files
        self.icon_map = {
            "01d": "day_clear.png",
            "01n": "night_full_moon_clear.png",
            "02d": "day_partial_cloud.png",
            "02n": "night_full_moon_partial_cloud.png",
            "03d": "cloudy.png",
            "03n": "cloudy.png",
            "04d": "overcast.png",
            "04n": "overcast.png",
            "09d": "rain.png",
            "09n": "rain.png",
            "10d": "day_rain.png",
            "10n": "night_full_moon_rain.png",
            "11d": "day_rain_thunder.png",
            "11n": "night_full_moon_rain_thunder.png",
            "13d": "day_snow.png",
            "13n": "night_full_moon_snow.png",
            "50d": "fog.png",
            "50n": "fog.png",
        }

    def get_icon_tilegrid(self, icon_code, x=0, y=0):
        """Load and return a TileGrid for the given weather icon code."""
        filename = self.icon_map.get(icon_code, "day_clear.png")
        filepath = "/icons/" + filename
        
        try:
            bitmap, palette = adafruit_imageload.load(filepath)
            # Only try to make transparent if it's a Palette (not ColorConverter)
            if hasattr(palette, '__len__'):
                # Find white color in palette and make it transparent
                for i in range(len(palette)):
                    color = palette[i]
                    # Check if color is white or near-white (RGB values all above 250)
                    r = (color >> 16) & 0xFF
                    g = (color >> 8) & 0xFF
                    b = color & 0xFF
                    if r >= 250 and g >= 250 and b >= 250:
                        palette.make_transparent(i)
                        break
            tile_grid = displayio.TileGrid(bitmap, pixel_shader=palette)
            tile_grid.x = x
            tile_grid.y = y
            return tile_grid
        except Exception as e:
            print(f"Error loading icon {filepath}: {e}")
            return None
        
    def get_icon_tilegrid64(self, icon_code, x=0, y=0):
        """Load and return a TileGrid for the given weather icon code."""
        filename = self.icon_map.get(icon_code, "day_clear.png")
        filepath = "/icons/64/" + filename
        
        try:
            bitmap, palette = adafruit_imageload.load(filepath)
            # Only try to make transparent if it's a Palette (not ColorConverter)
            if hasattr(palette, '__len__'):
                # Find white color in palette and make it transparent
                for i in range(len(palette)):
                    color = palette[i]
                    # Check if color is white or near-white (RGB values all above 250)
                    r = (color >> 16) & 0xFF
                    g = (color >> 8) & 0xFF
                    b = color & 0xFF
                    if r >= 250 and g >= 250 and b >= 250:
                        palette.make_transparent(i)
                        break
            tile_grid = displayio.TileGrid(bitmap, pixel_shader=palette)
            tile_grid.x = x
            tile_grid.y = y
            return tile_grid
        except Exception as e:
            print(f"Error loading icon {filepath}: {e}")
            return None
