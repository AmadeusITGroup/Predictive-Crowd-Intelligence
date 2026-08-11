"""
Event service for fetching and processing event data from various APIs.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class EventService:
    """Service for fetching and processing event data."""

    def __init__(self):
        """Initialize the event service with API keys from environment variables."""
        self.eventbrite_token = settings.EVENTBRITE_API_KEY
        self.ticketmaster_key = settings.TICKETMASTER_API_KEY
        self.use_mock = not (self.eventbrite_token or self.ticketmaster_key)

        if self.use_mock:
            logger.warning("No event API keys found. Using mock event data.")

    async def get_events_near_location(
        self,
        location_name: str,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        radius_km: int = 50,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        max_events: int = 20,
    ) -> List[Dict[str, Any]]:
        """
        Get events near a location from multiple sources.

        Args:
            location_name: Name of the location (for display and fallback)
            lat: Latitude of the location
            lon: Longitude of the location
            radius_km: Search radius in kilometers
            start_date: Start date for events (default: now)
            end_date: End date for events (default: 30 days from now)
            max_events: Maximum number of events to return

        Returns:
            List of events with their details
        """
        events = []

        # Set default date range if not provided
        now = datetime.utcnow()
        start_date = start_date or now
        end_date = end_date or (now + timedelta(days=30))

        # Convert radius to meters for APIs that use meters
        radius_meters = radius_km * 1000

        # Get events from all available sources
        try:
            if self.eventbrite_token and lat and lon:
                eventbrite_events = await self._get_eventbrite_events(
                    lat, lon, radius_meters, start_date, end_date, max_events
                )
                events.extend(eventbrite_events)

            if self.ticketmaster_key and lat and lon:
                ticketmaster_events = await self._get_ticketmaster_events(
                    lat, lon, radius_km, start_date, end_date, max_events
                )
                events.extend(ticketmaster_events)

        except Exception as e:
            logger.error(f"Error fetching events: {str(e)}", exc_info=True)

        # If no events were found or APIs failed, use mock data
        if not events or self.use_mock:
            return self._get_mock_events(location_name, max_events)

        # Sort events by date and limit results
        events.sort(key=lambda x: x.get("start_time", ""))
        return events[:max_events]

    async def _get_eventbrite_events(
        self,
        lat: float,
        lon: float,
        radius_meters: int,
        start_date: datetime,
        end_date: datetime,
        max_events: int,
    ) -> List[Dict[str, Any]]:
        """Get events from Eventbrite API."""
        if not self.eventbrite_token:
            return []

        try:
            logger.info(
                f"Fetching up to {max_events} events from Eventbrite for location ({lat}, {lon})"
            )
            url = "https://www.eventbriteapi.com/v3/events/search/"
            headers = {"Authorization": f"Bearer {self.eventbrite_token}"}

            params = {
                "location.latitude": lat,
                "location.longitude": lon,
                "location.within": f"{radius_meters}m",
                "start_date.range_start": start_date.strftime("%Y-%m-%dT%H:%M:%S"),
                "start_date.range_end": end_date.strftime("%Y-%m-%dT%H:%M:%S"),
                "expand": "venue,organizer",
                "sort_by": "date",
                "page_size": min(max_events, 50),
            }

            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()

                events = []
                for event in data.get("events", []):
                    try:
                        event_data = {
                            "id": f"eventbrite_{event['id']}",
                            "name": event["name"]["text"],
                            "description": event.get("description", {}).get("text", ""),
                            "url": event.get("url"),
                            "start_time": event["start"]["utc"],
                            "end_time": event["end"]["utc"],
                            "source": "Eventbrite",
                            "venue": {
                                "name": event.get("venue", {}).get("name", "Unknown Venue"),
                                "address": event.get("venue", {})
                                .get("address", {})
                                .get("localized_address_display", ""),
                                "lat": event.get("venue", {}).get("latitude"),
                                "lon": event.get("venue", {}).get("longitude"),
                            },
                            "is_free": event.get("is_free", False),
                            "logo_url": (event.get("logo", {}) or {}).get("url", ""),
                            "category": event.get("category_id", ""),
                        }
                        events.append(event_data)
                    except (KeyError, TypeError) as e:
                        logger.warning(f"Error processing Eventbrite event: {str(e)}")
                        continue

                logger.info(f"Successfully fetched {len(events)} events from Eventbrite.")
                return events

        except Exception as e:
            logger.error(f"Error fetching from Eventbrite: {str(e)}", exc_info=True)
            return []

    async def _get_ticketmaster_events(
        self,
        lat: float,
        lon: float,
        radius_km: int,
        start_date: datetime,
        end_date: datetime,
        max_events: int,
    ) -> List[Dict[str, Any]]:
        """Get events from Ticketmaster API."""
        if not self.ticketmaster_key:
            return []

        try:
            logger.info(
                f"Fetching up to {max_events} events from Ticketmaster for location ({lat}, {lon})"
            )
            url = "https://app.ticketmaster.com/discovery/v2/events.json"

            params = {
                "apikey": self.ticketmaster_key,
                "latlong": f"{lat},{lon}",
                "radius": radius_km,
                "unit": "km",
                "startDateTime": f"{start_date.strftime('%Y-%m-%dT%H:%M:%SZ')},*",
                "endDateTime": f"{end_date.strftime('%Y-%m-%dT%H:%M:%SZ')},*",
                "size": min(max_events, 50),
                "sort": "date,asc",
            }

            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                events = []
                for event in data.get("_embedded", {}).get("events", []):
                    try:
                        # Get the first venue (there's usually only one)
                        venue = event.get("_embedded", {}).get("venues", [{}])[0]

                        event_data = {
                            "id": f"ticketmaster_{event['id']}",
                            "name": event.get("name", ""),
                            "description": event.get("info", ""),
                            "url": event.get("url"),
                            "start_time": event["dates"]["start"].get("dateTime")
                            or event["dates"]["start"].get("localDate"),
                            "end_time": (
                                event.get("dates", {}).get("end", {}).get("dateTime")
                                or event.get("dates", {}).get("end", {}).get("localDate")
                            ),
                            "source": "Ticketmaster",
                            "venue": {
                                "name": venue.get("name", ""),
                                "address": venue.get("address", {}).get("line1", ""),
                                "city": venue.get("city", {}).get("name", ""),
                                "country": venue.get("country", {}).get("name", ""),
                                "lat": venue.get("location", {}).get("latitude"),
                                "lon": venue.get("location", {}).get("longitude"),
                            },
                            "is_free": False,  # Ticketmaster doesn't provide this info
                            "logo_url": next(
                                (
                                    img["url"]
                                    for img in event.get("images", [])
                                    if img.get("ratio") == "16_9" and img.get("width") >= 1024
                                ),
                                "",
                            ),
                            "category": event.get("classifications", [{}])[0]
                            .get("segment", {})
                            .get("name", ""),
                        }
                        events.append(event_data)
                    except (KeyError, TypeError, IndexError) as e:
                        logger.warning(f"Error processing Ticketmaster event: {str(e)}")
                        continue

                logger.info(f"Successfully fetched {len(events)} events from Ticketmaster.")
                return events

        except Exception as e:
            logger.error(f"Error fetching from Ticketmaster: {str(e)}")
            return []

    def _get_mock_events(self, location_name: str, count: int = 10) -> List[Dict[str, Any]]:
        """Generate mock event data for testing."""
        import random
        from datetime import datetime, timedelta

        # Different types of events
        event_types = [
            "Concert",
            "Festival",
            "Conference",
            "Exhibition",
            "Sports",
            "Theater",
            "Comedy Show",
            "Workshop",
            "Meetup",
            "Expo",
        ]

        # Different venues
        venues = [
            "City Center",
            "Main Square",
            "Convention Center",
            "Stadium",
            "Park",
            "Concert Hall",
            "Theater District",
            "Waterfront",
            "Arena",
            "Plaza",
        ]

        events = []
        now = datetime.utcnow()

        for i in range(count):
            # Generate a random date in the next 30 days
            days_ahead = random.randint(0, 30)
            start_time = now + timedelta(days=days_ahead, hours=random.randint(9, 20))

            # Random event duration (1-4 hours)
            duration_hours = random.randint(1, 4)
            end_time = start_time + timedelta(hours=duration_hours)

            event_type = random.choice(event_types)
            venue = f"{random.choice(venues)} {random.randint(1, 5)}"

            events.append(
                {
                    "id": f"mock_event_{i}",
                    "name": f"{event_type} in {location_name}",
                    "description": f"Join us for an amazing {event_type.lower()} in {location_name}!",
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "source": "Mock Data",
                    "venue": {
                        "name": venue,
                        "address": f"{random.randint(1, 1000)} {venue} St, {location_name}",
                        "lat": None,
                        "lon": None,
                    },
                    "is_free": random.random() > 0.7,  # 30% chance of being free
                    "logo_url": "",
                    "category": event_type,
                    "is_mock": True,
                }
            )

        return events


# Create a singleton instance
event_service = EventService()
