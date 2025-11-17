import base64
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class AmadeusService:
    """
    Service for interacting with Amadeus Travel APIs to get flight and travel-related data.
    """

    AUTH_URL = "https://test.api.amadeus.com/v1/security/oauth2/token"
    BASE_URL = "https://test.api.amadeus.com/v1"

    def __init__(self):
        self.api_key = settings.AMADEUS_API_KEY
        self.api_secret = settings.AMADEUS_API_SECRET
        self.access_token = None
        self.token_expiry = None

        if not self.api_key or not self.api_secret:
            logger.warning(
                "Amadeus API credentials not fully configured. Amadeus features will be disabled."
            )

    async def _get_access_token(self) -> Optional[str]:
        """
        Get an OAuth2 access token from Amadeus API.
        """
        if not self.api_key or not self.api_secret:
            return None

        # Return cached token if it's still valid
        if (
            self.access_token
            and self.token_expiry
            and self.token_expiry > datetime.utcnow() + timedelta(minutes=5)
        ):
            return self.access_token

        auth_string = f"{self.api_key}:{self.api_secret}"
        auth_bytes = auth_string.encode("ascii")
        base64_auth = base64.b64encode(auth_bytes).decode("ascii")

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {base64_auth}",
        }

        data = "grant_type=client_credentials"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.AUTH_URL, headers=headers, data=data)
                response.raise_for_status()
                token_data = response.json()

                self.access_token = token_data.get("access_token")
                expires_in = token_data.get(
                    "expires_in", 1800
                )  # Default to 30 minutes if not provided
                self.token_expiry = datetime.utcnow() + timedelta(seconds=expires_in)

                return self.access_token

        except Exception as e:
            logger.error(f"Error getting Amadeus access token: {str(e)}")
            return None

    async def _make_amadeus_request(
        self, endpoint: str, params: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Make a request to the Amadeus API.
        """
        token = await self._get_access_token()
        if not token:
            return None

        url = f"{self.BASE_URL}/{endpoint}"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params)

                if response.status_code == 401:  # Token expired
                    self.access_token = None
                    return await self._make_amadeus_request(endpoint, params)

                response.raise_for_status()
                return response.json()

        except Exception as e:
            logger.error(f"Error making Amadeus API request to {endpoint}: {str(e)}")
            return None

    async def get_flight_offers(
        self,
        origin: str,
        destination: str,
        departure_date: str,
        return_date: Optional[str] = None,
        adults: int = 1,
        max_results: int = 5,
    ) -> List[Dict]:
        """
        Get flight offers between two locations.
        """
        endpoint = "shopping/flight-offers"
        params = {
            "originLocationCode": origin,
            "destinationLocationCode": destination,
            "departureDate": departure_date,
            "adults": adults,
            "max": max_results,
        }

        if return_date:
            params["returnDate"] = return_date

        data = await self._make_amadeus_request(endpoint, params)
        return data.get("data", []) if data else []

    async def get_flight_traffic(
        self,
        origin: Optional[str] = None,
        destination: Optional[str] = None,
        period: str = "2017-01",
        direction: str = "ARRIVING",  # or 'DEPARTING'
    ) -> Dict:
        """
        Get flight traffic data for an airport.
        Note: This is a simulated implementation as the actual API might have different endpoints.
        """
        if origin and not destination:
            # Get all flights arriving at origin
            # Simulated data - in a real app, you would call the actual API
            return {
                "origin": origin,
                "period": period,
                "direction": direction,
                "flight_count": 1200,  # Simulated data
                "passenger_count": 180000,  # Simulated data
                "average_load_factor": 0.82,  # Simulated data
                "top_destinations": [
                    {"iata_code": "JFK", "flight_count": 150, "passenger_count": 22500},
                    {"iata_code": "LAX", "flight_count": 140, "passenger_count": 21000},
                    {"iata_code": "ORD", "flight_count": 130, "passenger_count": 19500},
                ],
            }
        elif destination and not origin:
            # Get all flights departing from destination
            return {
                "destination": destination,
                "period": period,
                "direction": direction,
                "flight_count": 1100,  # Simulated data
                "passenger_count": 165000,  # Simulated data
                "average_load_factor": 0.78,  # Simulated data
                "top_destinations": [
                    {"iata_code": "SFO", "flight_count": 120, "passenger_count": 18000},
                    {"iata_code": "MIA", "flight_count": 100, "passenger_count": 15000},
                    {"iata_code": "SEA", "flight_count": 90, "passenger_count": 13500},
                ],
            }
        else:
            # Get flight traffic between origin and destination
            return {
                "origin": origin,
                "destination": destination,
                "period": period,
                "flight_count": 45,  # Simulated data
                "passenger_count": 6750,  # Simulated data
                "average_load_factor": 0.85,  # Simulated data
                "airlines": [
                    {"iata_code": "AA", "flight_count": 20, "market_share": 0.44},
                    {"iata_code": "DL", "flight_count": 15, "market_share": 0.33},
                    {"iata_code": "UA", "flight_count": 10, "market_share": 0.22},
                ],
            }

    async def get_hotel_offers(
        self,
        city_code: str,
        check_in_date: str,
        check_out_date: str,
        adults: int = 1,
        max_results: int = 5,
    ) -> List[Dict]:
        """
        Get hotel offers in a city.
        """
        endpoint = "shopping/hotel-offers"
        params = {
            "cityCode": city_code,
            "checkInDate": check_in_date,
            "checkOutDate": check_out_date,
            "adults": adults,
            "roomQuantity": 1,
            "ratings": "1,2,3,4,5",
            "bestRateOnly": "true",
            "view": "FULL",
            "sort": "NONE",
        }

        data = await self._make_amadeus_request(endpoint, params)
        return data.get("data", []) if data else []

    async def get_hotel_analytics(
        self,
        city_code: str,
        check_in_date: str,
        check_out_date: str,
        view_by: str = "DATE",  # or 'WEEK', 'MONTH'
    ) -> Dict:
        """
        Get analytics about hotel bookings in a city.
        Note: This is a simulated implementation.
        """
        # Simulated data - in a real app, you would call the actual API
        return {
            "city_code": city_code,
            "check_in_date": check_in_date,
            "check_out_date": check_out_date,
            "average_daily_rate": 175.50,
            "occupancy_rate": 0.72,
            "available_properties": 245,
            "average_lead_time": 14,
            "price_trend": "increasing",  # or 'decreasing', 'stable'
            "price_change_percentage": 8.5,
            "demand_trend": "high",  # or 'medium', 'low'
            "average_length_of_stay": 2.8,
        }

    async def get_travel_analytics(
        self,
        origin_city_code: str,
        destination_city_code: str,
        period: str = "2023-01",
    ) -> Dict:
        """
        Get travel analytics between two cities.
        Note: This is a simulated implementation.
        """
        # Simulated data - in a real app, you would call the actual API
        return {
            "origin_city_code": origin_city_code,
            "destination_city_code": destination_city_code,
            "period": period,
            "total_travelers": 12500,
            "average_trip_duration": 4.2,
            "top_travel_periods": [
                {"period": "2023-06", "traveler_count": 2500, "average_price": 450.00},
                {"period": "2023-07", "traveler_count": 3200, "average_price": 520.00},
                {"period": "2023-08", "traveler_count": 2800, "average_price": 480.00},
            ],
            "travel_purpose_distribution": [
                {"purpose": "LEISURE", "percentage": 65},
                {"purpose": "BUSINESS", "percentage": 25},
                {"purpose": "OTHER", "percentage": 10},
            ],
            "average_booking_lead_time": 45,  # days
            "cancellation_rate": 0.15,  # 15%
        }


# Create a singleton instance
amadeus_service = AmadeusService()
