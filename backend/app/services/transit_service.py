"""
Transit service for fetching and processing public transit data.
Uses OpenTripPlanner (OTP) as the primary data source.
"""

import logging
import os
import random
from datetime import datetime
from typing import Any, Dict, List

import httpx

logger = logging.getLogger(__name__)


class TransitService:
    """Service for fetching and processing transit data."""

    def __init__(self):
        """Initialize the transit service with configuration."""
        # Default OTP endpoint (can be overridden with environment variable)
        self.otp_endpoint = os.getenv("OTP_ENDPOINT", "http://localhost:8080/otp/routers/default")
        # Default to mock data if the default localhost OTP is used and no explicit setting is provided
        default_mock_setting = (
            "true" if self.otp_endpoint == "http://localhost:8080/otp/routers/default" else "false"
        )
        self.use_mock = os.getenv("USE_MOCK_TRANSIT", default_mock_setting).lower() == "true"

        if self.use_mock:
            logger.warning("Using mock transit data")

    async def get_transit_info(
        self, lat: float, lon: float, radius_km: float = 1.0, max_results: int = 10
    ) -> Dict[str, Any]:
        """
        Get transit information for a specific location.

        Args:
            lat: Latitude of the location
            lon: Longitude of the location
            radius_km: Search radius in kilometers
            max_results: Maximum number of transit stops to return

        Returns:
            Dictionary containing transit information
        """
        if self.use_mock or not self.otp_endpoint:
            return self._get_mock_transit_info(lat, lon, radius_km, max_results)

        try:
            # First, find nearby transit stops
            stops = await self._get_nearby_stops(lat, lon, radius_km, max_results)

            # Get arrival/departure information for each stop
            transit_info = {
                "location": {"lat": lat, "lon": lon},
                "timestamp": datetime.utcnow().isoformat(),
                "stops": [],
                "alerts": [],
            }

            for stop in stops:
                stop_id = stop.get("id")
                if stop_id:
                    arrivals = await self._get_stop_arrivals(stop_id)
                    stop["arrivals"] = arrivals
                    transit_info["stops"].append(stop)

            # Get service alerts
            alerts = await self._get_service_alerts(lat, lon, radius_km)
            transit_info["alerts"] = alerts

            return transit_info

        except Exception as e:
            logger.error(f"Error getting transit info: {str(e)}", exc_info=True)
            # Fall back to mock data on error
            return self._get_mock_transit_info(lat, lon, radius_km, max_results)

    async def _get_nearby_stops(
        self, lat: float, lon: float, radius_km: float, max_results: int
    ) -> List[Dict[str, Any]]:
        """Get transit stops near a location."""
        try:
            # Convert km to meters for OTP
            radius_meters = int(radius_km * 1000)

            url = f"{self.otp_endpoint}/index/stops"
            params = {"lat": lat, "lon": lon, "radius": radius_meters, "maxResults": max_results}

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                stops = []
                for stop in data.get("stops", [])[:max_results]:
                    stops.append(
                        {
                            "id": stop.get("id"),
                            "name": stop.get("name", "Unknown Stop"),
                            "code": stop.get("code", ""),
                            "lat": stop.get("lat"),
                            "lon": stop.get("lon"),
                            "routes": [
                                {
                                    "id": route.get("id"),
                                    "short_name": route.get("shortName", ""),
                                    "long_name": route.get("longName", ""),
                                    "type": route.get("mode", "UNKNOWN"),
                                }
                                for route in stop.get("routes", [])
                            ],
                        }
                    )

                logger.info(f"Found {len(stops)} nearby transit stops.")
                return stops

        except Exception as e:
            logger.error(f"Error fetching nearby stops: {str(e)}", exc_info=True)
            return []

    async def _get_stop_arrivals(self, stop_id: str) -> List[Dict[str, Any]]:
        """Get arrival/departure information for a specific stop."""
        try:
            logger.info(f"Fetching arrivals for stop ID: {stop_id}")
            url = f"{self.otp_endpoint}/index/stops/{stop_id}/stoptimes"

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                arrivals = []
                for arrival in data.get("times", [])[:5]:  # Limit to next 5 arrivals
                    arrivals.append(
                        {
                            "route_id": arrival.get("routeId"),
                            "trip_id": arrival.get("tripId"),
                            "headsign": arrival.get("headsign", ""),
                            "scheduled_arrival": arrival.get("scheduledArrival"),
                            "realtime_arrival": arrival.get("realtimeArrival"),
                            "arrival_delay": arrival.get("arrivalDelay", 0),
                            "scheduled_departure": arrival.get("scheduledDeparture"),
                            "realtime_departure": arrival.get("realtimeDeparture"),
                            "departure_delay": arrival.get("departureDelay", 0),
                            "service_day": arrival.get("serviceDay"),
                            "realtime": arrival.get("realtime", False),
                            "realtime_state": arrival.get("realtimeState", ""),
                            "pickup_type": arrival.get("pickupType", 0),
                            "dropoff_type": arrival.get("dropOffType", 0),
                        }
                    )

                logger.info(f"Found {len(arrivals)} arrivals for stop ID: {stop_id}")
                return arrivals

        except Exception as e:
            logger.error(f"Error fetching stop arrivals for {stop_id}: {str(e)}", exc_info=True)
            return []

    async def _get_service_alerts(
        self, lat: float, lon: float, radius_km: float
    ) -> List[Dict[str, Any]]:
        """Get service alerts for a specific area."""
        try:
            logger.info(f"Fetching service alerts for ({lat}, {lon}) with radius {radius_km}km")
            # Convert km to meters for OTP
            radius_meters = int(radius_km * 1000)

            url = f"{self.otp_endpoint}/index/alerts"
            params = {"lat": lat, "lon": lon, "radius": radius_meters}

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                alerts = []
                for alert in data.get("alerts", [])[:10]:  # Limit to 10 most recent alerts
                    alerts.append(
                        {
                            "id": alert.get("id"),
                            "header": alert.get("alertHeaderText", ""),
                            "description": alert.get("alertDescriptionText", ""),
                            "url": alert.get("alertUrl", ""),
                            "start_time": alert.get("effectiveStartDate"),
                            "end_time": alert.get("effectiveEndDate"),
                            "cause": alert.get("cause"),
                            "effect": alert.get("effect"),
                            "severity": alert.get("severity"),
                        }
                    )

                logger.info(f"Found {len(alerts)} service alerts.")
                return alerts

        except Exception as e:
            logger.error(f"Error fetching service alerts: {str(e)}", exc_info=True)
            return []

    def _get_mock_transit_info(
        self, lat: float, lon: float, radius_km: float, max_results: int
    ) -> Dict[str, Any]:
        """Generate mock transit information for testing."""
        from datetime import datetime, timedelta

        # Different types of transit
        transit_types = ["SUBWAY", "BUS", "TRAM", "RAIL", "FERRY"]
        route_names = ["Red", "Blue", "Green", "Yellow", "Purple", "Express", "Local"]
        directions = ["Northbound", "Southbound", "Eastbound", "Westbound"]

        stops = []
        now = datetime.utcnow()

        # Generate mock stops
        for i in range(min(max_results, 5)):  # Max 5 mock stops
            stop_lat = lat + (random.uniform(-0.01, 0.01) * (i + 1))
            stop_lon = lon + (random.uniform(-0.01, 0.01) * (i + 1))

            # Generate mock routes for this stop
            num_routes = random.randint(1, 3)
            routes = []
            for _ in range(num_routes):
                route_type = random.choice(transit_types)
                routes.append(
                    {
                        "id": f"route_{random.randint(1000, 9999)}",
                        "short_name": f"{random.choice(route_names)} {random.randint(1, 10)}",
                        "long_name": f"{random.choice(directions)} {random.choice(['Line', 'Route'])}",
                        "type": route_type,
                    }
                )

            # Generate mock arrivals
            arrivals = []
            for j in range(3):  # Next 3 arrivals
                delay = random.randint(0, 5)
                scheduled_time = now + timedelta(minutes=5 * (j + 1))
                realtime = random.random() > 0.3  # 70% chance of realtime data

                arrivals.append(
                    {
                        "route_id": routes[0]["id"],
                        "trip_id": f"trip_{random.randint(10000, 99999)}",
                        "headsign": f"To {random.choice(['Downtown', 'City Center', 'Terminal'])}",
                        "scheduled_arrival": scheduled_time.isoformat(),
                        "realtime_arrival": (
                            (scheduled_time + timedelta(minutes=delay)).isoformat()
                            if realtime
                            else None
                        ),
                        "arrival_delay": delay if realtime else 0,
                        "realtime": realtime,
                        "realtime_state": "UPDATED" if realtime else "SCHEDULED",
                    }
                )

            stops.append(
                {
                    "id": f"stop_{random.randint(10000, 99999)}",
                    "name": f"{random.choice(['Main', 'Central', 'City', 'Park', 'Union'])} {random.choice(['Station', 'Stop', 'Terminal'])}",
                    "code": f"{random.choice(['A', 'B', 'C', 'D', 'E'])}{random.randint(1, 50)}",
                    "lat": stop_lat,
                    "lon": stop_lon,
                    "routes": routes,
                    "arrivals": arrivals,
                }
            )

        # Generate mock alerts
        alert_messages = [
            "Delays expected due to construction",
            "Weekend service changes in effect",
            "Elevator out of service at Main Station",
            "Increased service for special event",
        ]

        num_alerts = random.randint(0, 3)
        alerts = []
        for _ in range(num_alerts):
            start_time = now - timedelta(hours=random.randint(1, 24))
            end_time = now + timedelta(hours=random.randint(1, 72))
            alerts.append(
                {
                    "id": f"alert_{random.randint(1000, 9999)}",
                    "header": random.choice(alert_messages),
                    "description": "Please allow extra time for your journey.",
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "severity": random.choice(["WARNING", "SEVERE", "INFO"]),
                }
            )

        return {
            "location": {"lat": lat, "lon": lon},
            "timestamp": now.isoformat(),
            "stops": stops,
            "alerts": alerts,
            "is_mock": True,
        }


# Create a singleton instance
transit_service = TransitService()
