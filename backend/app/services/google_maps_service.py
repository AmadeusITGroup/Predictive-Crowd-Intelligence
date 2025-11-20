import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class GoogleMapsService:
    """
    Service for interacting with Google Maps APIs to get real-time data.
    """

    BASE_URL = "https://maps.googleapis.com/maps/api/place"

    def __init__(self):
        self.api_key = settings.GOOGLE_MAPS_API_KEY
        if not self.api_key:
            logger.warning(
                "Google Maps API key not configured. Google Maps features will be disabled."
            )

    async def get_place_details(self, place_id: str) -> Optional[Dict]:
        """
        Get detailed information about a place using its Google Place ID.
        """
        if not self.api_key:
            return None

        url = f"{self.BASE_URL}/details/json"
        params = {
            "place_id": place_id,
            "fields": (
                "name,formatted_address,geometry,place_id,types,"
                "formatted_phone_number,opening_hours,price_level,rating,"
                "user_ratings_total,photos,reviews"
            ),
            "key": self.api_key,
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                if data.get("status") == "OK":
                    return data.get("result")
                else:
                    logger.error(
                        f"Google Places API error: {data.get('error_message', 'Unknown error')}"
                    )
                    return None

        except Exception as e:
            logger.error(f"Error fetching Google Place details: {str(e)}")
            return None

    async def get_place_photos(self, place_id: str, max_photos: int = 3) -> List[str]:
        """
        Get photo URLs for a place.
        """
        if not self.api_key:
            return []

        place_details = await self.get_place_details(place_id)
        if not place_details or "photos" not in place_details:
            return []

        photo_urls = []
        for photo in place_details["photos"][:max_photos]:
            try:
                photo_reference = photo.get("photo_reference")
                if photo_reference:
                    url = "https://maps.googleapis.com/maps/api/place/photo"
                    params = {
                        "maxwidth": 800,
                        "photoreference": photo_reference,
                        "key": self.api_key,
                    }
                    photo_urls.append(f"{url}?{'&'.join([f'{k}={v}' for k, v in params.items()])}")
            except Exception as e:
                logger.error(f"Error processing photo: {str(e)}")
                continue

        return photo_urls

    async def get_nearby_places(
        self,
        location: Tuple[float, float],
        radius: int = 5000,  # meters
        place_type: Optional[str] = None,
        keyword: Optional[str] = None,
        max_results: int = 20,
    ) -> List[Dict]:
        """
        Search for places near a location.
        """
        if not self.api_key:
            return []

        url = f"{self.BASE_URL}/nearbysearch/json"
        params = {"location": f"{location[0]},{location[1]}", "radius": radius, "key": self.api_key}

        if place_type:
            params["type"] = place_type
        if keyword:
            params["keyword"] = keyword

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                if data.get("status") == "OK":
                    return data.get("results", [])[:max_results]
                else:
                    logger.error(
                        f"Google Places API error: {data.get('error_message', 'Unknown error')}"
                    )
                    return []

        except Exception as e:
            logger.error(f"Error searching nearby places: {str(e)}")
            return []

    async def get_popular_times(self, place_id: str, days_ahead: int = 7) -> Dict[str, List[Dict]]:
        """
        Get historical and predicted popular times for a place.
        Note: This is a simulated implementation since the official API doesn't provide this data.
        In a real implementation, you would need to use a third-party service or collect this data over time.
        """
        if not self.api_key:
            return {}

        # Simulated data - in a real app, you would collect this data over time
        # or use a third-party service that provides this information
        popular_times = {}
        now = datetime.now()

        for day_offset in range(days_ahead):
            date = now + timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")
            day_of_week = date.weekday()  # 0 = Monday, 6 = Sunday

            # Generate some fake data that varies by day of week
            if day_of_week < 5:  # Weekday
                base_level = 30
                peak_hour = 12 + day_of_week  # Vary peak hour slightly by day
            else:  # Weekend
                base_level = 50
                peak_hour = 14  # Later peak on weekends

            hours = []
            for hour in range(0, 24):
                # Create a bell curve around the peak hour
                distance_from_peak = abs(hour - peak_hour)
                busyness = max(base_level, 100 - (distance_from_peak**2) * 5)

                # Add some randomness
                busyness += (hash(f"{date_str}{hour}") % 20) - 10
                busyness = max(0, min(100, busyness))

                hours.append(
                    {
                        "hour": hour,
                        "busyness": busyness / 100,  # Convert to 0-1 scale
                        "timestamp": date.replace(
                            hour=hour, minute=0, second=0, microsecond=0
                        ).isoformat(),
                    }
                )

            popular_times[date_str] = hours

        return popular_times

    async def get_traffic_data(
        self, origin: Tuple[float, float], destination: Tuple[float, float]
    ) -> Optional[Dict]:
        """
        Get traffic data between two points.
        """
        if not self.api_key:
            return None

        url = "https://maps.googleapis.com/maps/api/directions/json"
        params = {
            "origin": f"{origin[0]},{origin[1]}",
            "destination": f"{destination[0]},{destination[1]}",
            "departure_time": "now",
            "traffic_model": "best_guess",
            "key": self.api_key,
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                if data.get("status") == "OK":
                    route = data.get("routes", [{}])[0]
                    leg = route.get("legs", [{}])[0]

                    duration = leg.get("duration", {}).get("value")  # in seconds
                    duration_in_traffic = leg.get("duration_in_traffic", {}).get("value", duration)

                    if duration and duration_in_traffic:
                        traffic_ratio = min(1.0, duration_in_traffic / duration)
                        traffic_level = min(1.0, (traffic_ratio - 1.0) * 2.0)  # Scale to 0-1
                    else:
                        traffic_level = 0.5  # Default to medium if we can't calculate

                    return {
                        "duration_seconds": duration,
                        "duration_in_traffic_seconds": duration_in_traffic,
                        "traffic_level": traffic_level,  # 0-1 scale
                        "distance_meters": leg.get("distance", {}).get("value"),
                        "polyline": route.get("overview_polyline", {}).get("points"),
                    }
                else:
                    logger.error(
                        f"Google Directions API error: {data.get('error_message', 'Unknown error')}"
                    )
                    return None

        except Exception as e:
            logger.error(f"Error fetching traffic data: {str(e)}")
            return None


# Create a singleton instance
google_maps_service = GoogleMapsService()
