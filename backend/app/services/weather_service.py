"""
Weather service for fetching and processing weather data from OpenWeatherMap.
"""

import asyncio
import logging
from typing import Dict, Optional

from pyowm.owm import OWM

from app.core.config import settings

logger = logging.getLogger(__name__)


class WeatherService:
    """Service for fetching and processing weather data."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize the weather service with an optional API key."""
        self.api_key = api_key or settings.OPENWEATHER_API_KEY
        if not self.api_key:
            logger.warning("No OpenWeatherMap API key provided. Weather data will be mocked.")
            self.owm = None
        else:
            try:
                self.owm = OWM(self.api_key)
                self.weather_manager = self.owm.weather_manager()
            except Exception as e:
                logger.error(f"Failed to initialize OpenWeatherMap client: {str(e)}")
                self.owm = None

    async def get_weather_for_location(
        self, location_name: str, lat: Optional[float] = None, lon: Optional[float] = None
    ) -> Optional[Dict]:
        """
        Get current weather for a location.

        Args:
            location_name: Name of the location (for logging)
            lat: Latitude of the location (optional if using coordinates)
            lon: Longitude of the location (optional if using coordinates)

        Returns:
            Dictionary with weather data or None if not available
        """
        if not self.owm or not self.api_key:
            # Return mock data if OpenWeatherMap is not configured
            return self._get_mock_weather(location_name)

        try:
            if lat is not None and lon is not None:
                logger.info(f"Fetching weather for coordinates: ({lat}, {lon})")
                # Get weather by coordinates (more accurate)
                observation = await asyncio.to_thread(
                    self.weather_manager.weather_at_coords, lat, lon
                )
            else:
                logger.info(f"Fetching weather for location: {location_name}")
                # Fall back to location name search
                observation = await asyncio.to_thread(
                    self.weather_manager.weather_at_place, location_name
                )

            logger.info(f"Successfully fetched weather for {location_name}")

            weather = observation.weather

            return {
                "status": weather.status.lower(),
                "detailed_status": weather.detailed_status,
                "temperature": {
                    "temp": weather.temperature("celsius")["temp"],
                    "feels_like": weather.temperature("celsius")["feels_like"],
                    "temp_min": weather.temperature("celsius")["temp_min"],
                    "temp_max": weather.temperature("celsius")["temp_max"],
                },
                "humidity": weather.humidity,
                "pressure": {
                    "sea_level": weather.pressure.get("sea_level"),
                    "press": weather.pressure.get("press"),
                },
                "wind": {"speed": weather.wind().get("speed"), "deg": weather.wind().get("deg")},
                "clouds": weather.clouds,
                "rain": weather.rain,
                "snow": weather.snow,
                "sunrise": weather.sunrise_time(timeformat="iso"),
                "sunset": weather.sunset_time(timeformat="iso"),
                "reference_time": weather.reference_time(timeformat="iso"),
                "location": {
                    "name": observation.location.name,
                    "lat": observation.location.lat,
                    "lon": observation.location.lon,
                },
            }

        except Exception as e:
            logger.error(f"Error getting weather for {location_name}: {str(e)}", exc_info=True)
            # Fall back to mock data
            return self._get_mock_weather(location_name)

    def _get_mock_weather(self, location_name: str) -> Dict:
        """Generate mock weather data for testing."""
        import random
        from datetime import datetime, timezone

        # Simple hash of location name for consistent mock data
        location_hash = hash(location_name) % 4

        # Different weather conditions based on location hash
        if location_hash == 0:
            status = "clear"
            temp = 22 + random.uniform(-2, 2)
        elif location_hash == 1:
            status = "clouds"
            temp = 18 + random.uniform(-2, 2)
        elif location_hash == 2:
            status = "rain"
            temp = 15 + random.uniform(-2, 2)
        else:
            status = "thunderstorm"
            temp = 25 + random.uniform(-2, 2)

        now = datetime.now(timezone.utc)

        return {
            "status": status,
            "detailed_status": f"Mock {status} in {location_name}",
            "temperature": {
                "temp": round(temp, 1),
                "feels_like": round(temp + random.uniform(-1, 1), 1),
                "temp_min": round(temp - random.uniform(1, 3), 1),
                "temp_max": round(temp + random.uniform(1, 3), 1),
            },
            "humidity": random.randint(30, 90),
            "pressure": {
                "sea_level": 1015 + random.randint(-10, 10),
                "press": 1013 + random.randint(-10, 10),
            },
            "wind": {"speed": round(random.uniform(0.5, 10.0), 1), "deg": random.randint(0, 359)},
            "clouds": random.randint(0, 100),
            "reference_time": now.isoformat(),
            "location": {"name": location_name, "lat": 0.0, "lon": 0.0},
            "is_mock": True,  # Indicate this is mock data
        }

    async def get_forecast(
        self,
        location_name: str,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        days: int = 5,
    ) -> Optional[Dict]:
        """
        Get weather forecast for a location.

        Args:
            location_name: Name of the location
            lat: Latitude (optional)
            lon: Longitude (optional)
            days: Number of days to forecast (1-16)

        Returns:
            Dictionary with forecast data or None if not available
        """
        if not self.owm or not self.api_key:
            # Return empty forecast for mock data
            return {"forecast": [], "location": location_name, "is_mock": True}

        try:
            if lat is not None and lon is not None:
                logger.info(f"Fetching forecast for coordinates: ({lat}, {lon})")
                # Get forecast by coordinates
                forecast = await asyncio.to_thread(
                    self.weather_manager.forecast_at_coords, lat, lon, "3h"
                )
            else:
                logger.info(f"Fetching forecast for location: {location_name}")
                # Fall back to location name
                forecast = await asyncio.to_thread(
                    self.weather_manager.forecast_at_place, location_name, "3h"
                )

            logger.info(f"Successfully fetched forecast for {location_name}")

            # Get daily forecast
            forecast_data = []
            for weather in forecast.forecast:
                forecast_data.append(
                    {
                        "reference_time": weather.reference_time("iso"),
                        "status": weather.status.lower(),
                        "detailed_status": weather.detailed_status,
                        "temperature": weather.temperature("celsius"),
                        "humidity": weather.humidity,
                        "wind": weather.wind(),
                        "clouds": weather.clouds,
                        "rain": weather.rain,
                        "snow": weather.snow,
                    }
                )

            return {"forecast": forecast_data[:days], "location": location_name, "is_mock": False}

        except Exception as e:
            logger.error(f"Error getting forecast for {location_name}: {str(e)}")
            return {"forecast": [], "location": location_name, "is_mock": True, "error": str(e)}


# Create a singleton instance
weather_service = WeatherService()
