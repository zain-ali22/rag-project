# ingestion/weather_mcp.py
from fastmcp import FastMCP
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize MCP server
mcp = FastMCP("Weather MCP Server")

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
WEATHER_API_BASE = "http://api.weatherapi.com/v1"


# Implementation functions (can be called directly)
async def _get_current_weather_impl(city: str) -> str:
    """
    Get current weather for a city
    
    Args:
        city: Name of the city (e.g., "London", "New York", "Tokyo")
    """
    if not WEATHER_API_KEY:
        return "Error: WEATHER_API_KEY not configured. Please add it to your .env file"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{WEATHER_API_BASE}/current.json",
                params={
                    "key": WEATHER_API_KEY,
                    "q": city,
                    "aqi": "no"
                },
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()
            
            location = data["location"]
            current = data["current"]
            
            # Verify the returned location matches what was requested (with tolerance for case/spacing)
            returned_city = location['name'].lower().strip()
            requested_city = city.lower().strip()
            
            # Check if the returned city is similar enough to the requested one
            # It should at least contain the requested city name as a word
            if requested_city not in returned_city and returned_city not in requested_city:
                # Also check for partial match as a last resort
                requested_words = set(requested_city.split())
                returned_words = set(returned_city.split())
                if not requested_words.intersection(returned_words):
                    return f"Error: City name '{city}' not found. Got '{location['name']}' instead. Please enter a more specific or correctly spelled city name."
            
            weather_info = f"""Current Weather for {location['name']}, {location['country']}:

- Temperature: {current['temp_c']}°C ({current['temp_f']}°F)
- Condition: {current['condition']['text']}
- Humidity: {current['humidity']}%
- Wind Speed: {current['wind_kph']} km/h
- Wind Direction: {current['wind_dir']}
- Feels Like: {current['feelslike_c']}°C
- UV Index: {current['uv']}
- Last Updated: {current['last_updated']}"""
            
            return weather_info
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 400:
                return f"Error: City '{city}' not found. Please check the city name."
            elif e.response.status_code == 401:
                return "Error: Invalid API key. Please check your WEATHER_API_KEY in .env file"
            elif e.response.status_code == 403:
                return "Error: API key doesn't have permission or exceeded quota"
            else:
                return f"Error fetching weather: HTTP {e.response.status_code}"
        except httpx.TimeoutException:
            return "Error: Request timed out. Please try again."
        except Exception as e:
            return f"Error: {str(e)}"


async def _get_weather_forecast_impl(city: str, days: int = 3) -> str:
    """
    Get weather forecast for a city
    
    Args:
        city: Name of the city
        days: Number of days to forecast (1-3 for free tier)
    """
    if not WEATHER_API_KEY:
        return "Error: WEATHER_API_KEY not configured. Please add it to your .env file"
    
    days = min(max(1, days), 3)
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{WEATHER_API_BASE}/forecast.json",
                params={
                    "key": WEATHER_API_KEY,
                    "q": city,
                    "days": days,
                    "aqi": "no"
                },
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()
            
            location = data['location']
            
            # Verify the returned location matches what was requested
            returned_city = location['name'].lower().strip()
            requested_city = city.lower().strip()
            
            if requested_city not in returned_city and returned_city not in requested_city:
                requested_words = set(requested_city.split())
                returned_words = set(returned_city.split())
                if not requested_words.intersection(returned_words):
                    return f"Error: City name '{city}' not found. Got '{location['name']}' instead. Please enter a more specific or correctly spelled city name."
            
            forecast_info = f"Weather Forecast for {location['name']}, {location['country']}:\n\n"
            
            for day in data['forecast']['forecastday']:
                day_data = day['day']
                forecast_info += f"""📅 Date: {day['date']}
- Max Temperature: {day_data['maxtemp_c']}°C ({day_data['maxtemp_f']}°F)
- Min Temperature: {day_data['mintemp_c']}°C ({day_data['mintemp_f']}°F)
- Avg Temperature: {day_data['avgtemp_c']}°C
- Condition: {day_data['condition']['text']}
- Chance of Rain: {day_data['daily_chance_of_rain']}%
- Max Wind: {day_data['maxwind_kph']} km/h
- UV Index: {day_data['uv']}

"""
            
            return forecast_info.strip()
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 400:
                return f"Error: City '{city}' not found or invalid parameters"
            elif e.response.status_code == 401:
                return "Error: Invalid API key"
            else:
                return f"Error: HTTP {e.response.status_code}"
        except Exception as e:
            return f"Error: {str(e)}"


# MCP Tool wrappers
@mcp.tool()
async def get_current_weather(city: str) -> str:
    """Get current weather for a city"""
    return await _get_current_weather_impl(city)


@mcp.tool()
async def get_weather_forecast(city: str, days: int = 3) -> str:
    """Get weather forecast for 1-3 days"""
    return await _get_weather_forecast_impl(city, days)


