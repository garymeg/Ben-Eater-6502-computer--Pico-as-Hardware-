# weather.py
# Fetches weather and forecast data from an API
import json
import time

class WeatherManager:
    def __init__(self, api_key):
        self.api_key = api_key

    def fetch_weather(self, lat, lon, requests):
        """Fetch weather data and forecast from OpenWeatherMap API and save to JSON file."""
        try:
            # Get location name first via reverse geocoding
            location_name = self._reverse_geocode(lat, lon, requests)
            
            # Fetch current weather
            current_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={self.api_key}&units=metric"
            
            print(f"Fetching current weather from: {current_url}")
            current_response = requests.get(current_url)
            
            if current_response.status_code != 200:
                print(f"Weather API error: {current_response.status_code}")
                return self._get_fallback_data()
            
            current_data = current_response.json()
            
            print("Current Weather API Response:")
            print(json.dumps(current_data))
            
            # Fetch 5-day forecast (3-hour intervals)
            forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={self.api_key}&units=metric"
            
            print(f"Fetching forecast from: {forecast_url}")
            forecast_response = requests.get(forecast_url)
            
            forecast_list = []
            if forecast_response.status_code == 200:
                forecast_data = forecast_response.json()
                print("Forecast API Response:")
                print(json.dumps(forecast_data))
                
                # Parse forecast data - use all forecasts (every 3 hours)
                for item in forecast_data.get("list", []):
                    forecast_list.append({
                        "date": item["dt_txt"],
                        "temp": item["main"]["temp"],
                        "temp_min": item["main"]["temp_min"],
                        "temp_max": item["main"]["temp_max"],
                        "humidity": item["main"]["humidity"],
                        "icon": item["weather"][0]["icon"],
                        "description": item["weather"][0]["description"]
                    })
            else:
                print(f"Forecast API error: {forecast_response.status_code}")
            
            # Parse the weather data
            weather_data = {
                "fetch_time": time.time(),
                "location": {
                    "lat": lat,
                    "lon": lon,
                    "name": location_name
                },
                "current": {
                    "temp": current_data["main"]["temp"],
                    "feels_like": current_data["main"]["feels_like"],
                    "temp_min": current_data["main"]["temp_min"],
                    "temp_max": current_data["main"]["temp_max"],
                    "humidity": current_data["main"]["humidity"],
                    "pressure": current_data["main"]["pressure"],
                    "icon": current_data["weather"][0]["icon"],
                    "description": current_data["weather"][0]["description"],
                    "wind_speed": current_data.get("wind", {}).get("speed", 0),
                    "clouds": current_data.get("clouds", {}).get("all", 0)
                },
                "forecast": forecast_list
            }
            
            # Save to JSON file
            self._save_to_json(weather_data)
            
            # Print current weather summary
            print("\n=== CURRENT WEATHER ===")
            print(f"Location: {location_name}")
            print(f"Temperature: {weather_data['current']['temp']}C (Feels like: {weather_data['current']['feels_like']}C)")
            print(f"Conditions: {weather_data['current']['description']}")
            print(f"Humidity: {weather_data['current']['humidity']}%")
            print(f"Wind Speed: {weather_data['current']['wind_speed']} m/s")
            print(f"Hi: {weather_data['current']['temp_max']}C / Lo: {weather_data['current']['temp_min']}C")
            
            # Print forecast summary
            print(f"\n=== {len(forecast_list)} DAY FORECAST ===")
            for i, day in enumerate(forecast_list, 1):
                print(f"Day {i} ({day['date']}): {day['temp']}C - {day['description']}")
                print(f"  Hi: {day['temp_max']}C / Lo: {day['temp_min']}C, Humidity: {day['humidity']}%")
            print("=" * 40 + "\n")
            
            return weather_data
            
        except Exception as e:
            print(f"Error fetching weather: {e}")
            return self._get_fallback_data()
    
    def _reverse_geocode(self, lat, lon, requests):
        """Reverse geocode coordinates to get city and country."""
        try:
            # Use Nominatim (OpenStreetMap) for free reverse geocoding
            url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"
            headers = {"User-Agent": "WeatherClock/1.0"}
            
            print(f"Reverse geocoding: {lat}, {lon}")
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                address = data.get("address", {})
                
                # Try to get city name from various fields
                city = (address.get("city") or 
                       address.get("town") or 
                       address.get("village") or 
                       address.get("municipality") or
                       "Unknown")
                
                country = address.get("country", "")
                
                location_name = f"{city}, {country}" if country else city
                print(f"Location: {location_name}")
                return location_name
            else:
                print(f"Geocoding API error: {response.status_code}")
                return "Unknown Location"
                
        except Exception as e:
            print(f"Error reverse geocoding: {e}")
            return "Unknown Location"
    
    def _save_to_json(self, weather_data):
        """Save weather data to a JSON file."""
        try:
            with open("weather_data.json", "w") as f:
                json.dump(weather_data, f)
            print("Weather data saved to weather_data.json")
        except Exception as e:
            print(f"Error saving weather data: {e}")
    
    def _get_fallback_data(self):
        """Return fallback data if API fetch fails."""
        return {
            "fetch_time": time.time(),
            "location": {
                "lat": 0,
                "lon": 0,
                "name": "Unknown"
            },
            "current": {
                "temp": 20,
                "feels_like": 20,
                "temp_min": 15,
                "temp_max": 25,
                "humidity": 50,
                "pressure": 1013,
                "icon": "01d",
                "description": "No data",
                "wind_speed": 0,
                "clouds": 0
            },
            "forecast": []
        }
