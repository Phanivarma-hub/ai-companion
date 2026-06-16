import json
import urllib.request
import urllib.error
import urllib.parse
import os
from typing import Dict, Any

def get_weather(location: str) -> Dict[str, Any]:
    """
    Retrieve real-time weather conditions for a given location using the OpenWeatherMap API.
    Returns temperature (metric), condition, humidity, wind speed, and resolved city name.
    """
    from config import config_manager
    api_key = config_manager.get("open_weather_api_key")
    if not api_key:
        return {
            "success": False,
            "message": "OpenWeather API key is missing. Please configure 'open_weather_api_key' in settings.",
            "data": {}
        }

    if not location:
        return {
            "success": False,
            "message": "Location cannot be empty.",
            "data": {}
        }

    encoded_loc = urllib.parse.quote(location)
    url = f"https://api.openweathermap.org/data/2.5/weather?q={encoded_loc}&appid={api_key}&units=metric"

    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode("utf-8"))

        main_data = res_data.get("main", {})
        wind_data = res_data.get("wind", {})
        weather_list = res_data.get("weather", [])

        temp = main_data.get("temp", "N/A")
        humidity = main_data.get("humidity", "N/A")
        wind_speed = wind_data.get("speed", "N/A")
        weather_desc = weather_list[0].get("description", "unknown") if weather_list else "unknown"
        city_name = res_data.get("name", location)

        return {
            "success": True,
            "message": f"Weather in {city_name} is currently {temp}°C, {weather_desc}.",
            "data": {
                "temperature": f"{temp}°C",
                "condition": weather_desc.capitalize(),
                "humidity": f"{humidity}%",
                "wind": f"{wind_speed} m/s",
                "location": city_name
            }
        }
    except urllib.error.HTTPError as he:
        if he.code == 404:
            return {
                "success": False,
                "message": f"Location '{location}' not found. Please specify a valid city name.",
                "data": {}
            }
        return {
            "success": False,
            "message": f"Weather API returned status code {he.code}.",
            "data": {}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to retrieve weather: {str(e)}",
            "data": {}
        }
