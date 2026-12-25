# main.py
# Main entry point for the modular weather clock
import time
from Display import display
from gps import GPSManager
from weather import WeatherManager
from icon_manager import IconManager
import Pico_P2w_settings
import settings
from adafruit_display_shapes.line import Line
from adafruit_display_shapes.rect import Rect

def draw_forecast_graph(group, forecast_data, metric, icon_mgr, screen_width=480, screen_height=320):
    """
    Draw a line graph of forecast data in the bottom half of the screen.
    
    Args:
        group: Display group to add shapes to
        forecast_data: List of forecast dictionaries
        metric: String indicating which metric to graph ('temp', 'humidity', 'temp_max', 'temp_min')
        icon_mgr: IconManager instance for loading weather icons
        screen_width: Width of the display (default 480)
        screen_height: Height of the display (default 320)
    """
    if not forecast_data or len(forecast_data) == 0:
        return
    
    # Graph area - bottom half of screen
    graph_x = 10
    graph_y = 170  # Start below top half
    graph_width = screen_width - 20
    graph_height = 130  # Leave some margin at bottom
    
    # Draw background rectangle
    bg_rect = Rect(graph_x, graph_y, graph_width, graph_height, fill=0x000000, outline=0x444444)
    group.append(bg_rect)
    
    # Extract values for the selected metric
    values = []
    for day in forecast_data:
        if metric in day:
            values.append(day[metric])
    
    if len(values) < 2:
        return
    
    # Find min and max for scaling
    min_val = min(values)
    max_val = max(values)
    value_range = max_val - min_val
    if value_range == 0:
        value_range = 1  # Avoid division by zero
    
    # Calculate points
    x_step = graph_width / (len(values) - 1)
    
    # Draw vertical lines at midnight (00:00) to separate days
    for i, day in enumerate(forecast_data):
        if "date" in day and "00:00:00" in day["date"]:
            x = graph_x + int(i * x_step)
            midnight_line = Line(x, graph_y, x, graph_y + graph_height, color=0x666666)
            group.append(midnight_line)
    
    # Draw weather icons above graph for mid-morning and early evening
    # Group forecasts by day and find representative icons
    day_groups = {}  # {date: [forecasts]}
    for i, forecast in enumerate(forecast_data):
        if "date" in forecast:
            date_str = forecast["date"].split(" ")[0]  # Extract YYYY-MM-DD
            if date_str not in day_groups:
                day_groups[date_str] = []
            day_groups[date_str].append((i, forecast))
    
    # Draw icons for each day
    for date, forecasts in day_groups.items():
        # Check if this is a partial day (less than 12 hours of data)
        hours_in_day = len(forecasts) * 3  # Each forecast is 3 hours apart
        
        # Find morning (09:00-12:00) and evening (18:00-21:00) forecasts
        morning_forecast = None
        evening_forecast = None
        
        for idx, forecast in forecasts:
            time_part = forecast["date"].split(" ")[1]  # Extract HH:MM:SS
            hour = int(time_part.split(":")[0])
            
            if 9 <= hour <= 12 and morning_forecast is None:
                morning_forecast = (idx, forecast)
            elif 18 <= hour <= 21 and evening_forecast is None:
                evening_forecast = (idx, forecast)
        
        # For partial days with <12h, only show one icon
        if hours_in_day < 12:
            # Show the first available forecast icon
            if forecasts:
                idx, forecast = forecasts[0]
                x = graph_x + int(idx * x_step)
                icon_tile = icon_mgr.get_icon_tilegrid(forecast.get("icon", "01d"), 
                                                       x=x - 16, y=graph_y - 55)
                if icon_tile:
                    group.append(icon_tile)
        else:
            # Full day or near-full: show morning and evening icons
            if morning_forecast:
                idx, forecast = morning_forecast
                x = graph_x + int(idx * x_step)
                icon_tile = icon_mgr.get_icon_tilegrid(forecast.get("icon", "01d"), 
                                                       x=x - 16, y=graph_y - 55)
                if icon_tile:
                    group.append(icon_tile)
            
            if evening_forecast:
                idx, forecast = evening_forecast
                x = graph_x + int(idx * x_step)
                icon_tile = icon_mgr.get_icon_tilegrid(forecast.get("icon", "01n"), 
                                                       x=x - 16, y=graph_y - 55)
                if icon_tile:
                    group.append(icon_tile)
    
    # Draw lines connecting points
    for i in range(len(values) - 1):
        # Scale values to graph height (invert y because screen coordinates)
        y1 = graph_y + graph_height - int(((values[i] - min_val) / value_range) * graph_height)
        y2 = graph_y + graph_height - int(((values[i + 1] - min_val) / value_range) * graph_height)
        
        x1 = graph_x + int(i * x_step)
        x2 = graph_x + int((i + 1) * x_step)
        
        line = Line(x1, y1, x2, y2, color=0x00FF00)
        group.append(line)
    
    # Draw points
    for i, value in enumerate(values):
        y = graph_y + graph_height - int(((value - min_val) / value_range) * graph_height)
        x = graph_x + int(i * x_step)
        
        # Draw a small circle (using a filled rect as approximation)
        point = Rect(x - 2, y - 2, 5, 5, fill=0xFFFFFF)
        group.append(point)
    
    # Add title and scale labels
    from adafruit_display_text import label
    import terminalio
    
    # Metric name mapping
    metric_names = {
        'temp': 'Temperature',
        'humidity': 'Humidity',
        'temp_max': 'High Temp',
        'temp_min': 'Low Temp'
    }
    
    title_text = f"{metric_names.get(metric, metric)}: {min_val:.1f} - {max_val:.1f}"
    title_label = label.Label(terminalio.FONT, text=title_text, color=0xFFFFFF)
    title_label.x = graph_x-3
    title_label.y = graph_y - 5
    title_label.scale = 2
    group.append(title_label)

def get_location(gps, wifi_obj):
    """
    Get current location coordinates.
    Tries: 1) GPS, 2) WiFi geolocation, 3) Default from settings.toml
    Returns: (lat, lon) tuple
    """
    # Try GPS first
    coords = gps.get_coords()
    if coords:
        lat, lon = coords
        print("Using GPS coordinates")
        return lat, lon
    
    # Try WiFi geolocation
    if wifi_obj:
        # Use WiFi geolocation with fallback chain
        # Note: You can optionally pass a Google API key as parameter
        # lat, lon = wifi_obj.get_Location(google_api_key="YOUR_KEY_HERE")
        lat, lon = wifi_obj.get_Location()
        print(f"Using WiFi-based location: {lat}, {lon}")
        return lat, lon
    
    # Ultimate fallback: parse default lat/lon from settings.toml
    print("Falling back to settings.toml location")
    lat, lon = 0, 0
    try:
        with open("settings.toml") as f:
            for line in f:
                if line.strip().startswith("weatherLocation"):
                    # Example line: weatherLocation = [53.1438, 0.4037]
                    import re
                    match = re.search(r'\[(.*)\]', line)
                    if match:
                        latlon = match.group(1).split(',')
                        lat = float(latlon[0].strip())
                        lon = float(latlon[1].strip())
                    break
    except Exception as e:
        print("Could not read default lat/lon from settings.toml:", e)
    
    print(f"Using fallback location: {lat}, {lon}")
    return lat, lon

def run_weather_clock(screen, uart=None, wifi_obj=None, requests=None):
    display_obj = screen  # Use the display that was passed in
    gps = GPSManager(uart)
    icon_mgr = IconManager()

    # Get weather API key from settings.toml
    import os
    weather_api_key = os.getenv("weatherAPI")
    if not weather_api_key:
        print("Warning: weatherAPI not found in settings.toml, using default")
        weather_api_key = "826c5987c0d0aa7a7a4ef5f8fdd29841"
    
    weather_mgr = WeatherManager(weather_api_key)

    # Get initial location and fetch weather
    print("Getting initial location...")
    lat, lon = get_location(gps, wifi_obj)
    weather_data = weather_mgr.fetch_weather(lat, lon, requests)
    forecast_data = weather_data.get("forecast", [])
    weather_fetch_counter = 0  # Counter to track when to fetch weather (every 60 minutes)
    
    # Graph cycling variables
    graph_metrics = ['temp', 'humidity', 'temp_max', 'temp_min']
    current_metric_index = 0
    last_metric_change = time.monotonic()
    metric_display_duration = 10  # seconds

    while True:
        # Get current time
        t = time.localtime()
        time_str = "{:02d}:{:02d}:{:02d}".format(t.tm_hour, t.tm_min, t.tm_sec)
        
        # Fetch weather once per hour (every 60 minutes)
        if weather_fetch_counter >= 60:
            print("Hourly update: Getting current location...")
            lat, lon = get_location(gps, wifi_obj)
            weather_data = weather_mgr.fetch_weather(lat, lon, requests)
            forecast_data = weather_data.get("forecast", [])
            weather_fetch_counter = 0
        
        weather_fetch_counter += 1 if t.tm_sec == 0 else 0  # Increment counter every minute (when seconds are 0)
        
        # Cycle through graph metrics every 10 seconds
        current_time = time.monotonic()
        if current_time - last_metric_change >= metric_display_duration:
            current_metric_index = (current_metric_index + 1) % len(graph_metrics)
            last_metric_change = current_time
        
        current_metric = graph_metrics[current_metric_index]
        
        # Update display
        group = display_obj.create_group()
        
        # Clock in top left 1/4 of screen (240x160)
        # Split time into HH:MM and SS
        hour_min = "{:02d}:{:02d}".format(t.tm_hour, t.tm_min)
        seconds = "{:02d}".format(t.tm_sec)
        
        # Main time (HH:MM) - large
        time_label = display_obj.text_label(text=hour_min, x=10, y=30, scale=5)
        group.append(time_label)
        
        # Seconds - half size
        seconds_label = display_obj.text_label(text=seconds, x=165, y=20, scale=3)
        group.append(seconds_label)
        
        # Location label (below clock) - get from weather data
        location_name = weather_data["location"]["name"]
        location_label = display_obj.text_label(text=location_name, x=10, y=65, scale=2)
        group.append(location_label)
        
        # Current weather
        current = weather_data["current"]
        
        # Weather icon (64x64, positioned in top right of top-left quadrant)
        icon_tile = icon_mgr.get_icon_tilegrid64(current["icon"], x=405, y=10)
        if icon_tile:
            group.append(icon_tile)
        
        weather_text = "Temp    : {}C \nHumidity: {}%".format(int(current["temp"]), current["humidity"])
        weather_label = display_obj.text_label(text=weather_text, x=220, y=10, scale=2)
        group.append(weather_label)
        
        # Hi/Lo temps
        hilo_text = "Hi: {}C  Lo: {}C  wind {} m/s".format(int(current["temp_max"]), int(current["temp_min"]), current.get("wind_speed", 0))
        hilo_label = display_obj.text_label(text=hilo_text, x=10, y=85, scale=2)
        group.append(hilo_label)
        
        # Draw forecast graph in bottom half of screen
        if forecast_data:
            draw_forecast_graph(group, forecast_data, current_metric, icon_mgr,
                              screen_width=display_obj.width, 
                              screen_height=display_obj.height)
        
        display_obj.show(group)
        time.sleep(0.05)
