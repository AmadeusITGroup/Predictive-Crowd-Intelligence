"""
OpenStreetMap (OSM) service for fetching location data.
Uses the Overpass API to query OSM data.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple

import httpx
from geopy.distance import great_circle
from geopy.geocoders import Nominatim

logger = logging.getLogger(__name__)


class OSMService:
    """Service for fetching and processing OpenStreetMap data."""

    OVERPASS_API = "https://overpass-api.de/api/interpreter"

    def __init__(self):
        self.geolocator = Nominatim(user_agent="predictive_crowd_intelligence")

    async def get_location_coordinates(self, location_name: str) -> Optional[Tuple[float, float]]:
        """Get latitude and longitude for a location name."""
        try:
            logger.info(f"Geocoding location: {location_name}")
            # Run synchronous geocode in a separate thread to avoid blocking
            location = await asyncio.to_thread(self.geolocator.geocode, location_name)
            if location:
                logger.info(
                    f"Found coordinates for {location_name}: ({location.latitude}, {location.longitude})"
                )
                return (location.latitude, location.longitude)
            logger.warning(f"Could not find coordinates for location: {location_name}")
            return None
        except Exception as e:
            logger.error(f"Error geocoding {location_name}: {str(e)}", exc_info=True)
            return None

    async def get_pois_near_location(
        self, lat: float, lon: float, radius_km: int = 5, poi_types: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Get Points of Interest (POIs) near a location.

        Args:
            lat: Latitude of the center point
            lon: Longitude of the center point
            radius_km: Search radius in kilometers
            poi_types: List of OSM types to search for (e.g., ['tourism', 'amenity'])

        Returns:
            List of POIs with their details
        """
        if poi_types is None:
            poi_types = ["tourism", "amenity", "shop", "leisure"]

        # Convert km to degrees (approximate)
        radius_deg = radius_km / 111.0

        # Build the Overpass QL query
        bbox = f"{lat - radius_deg},{lon - radius_deg},{lat + radius_deg},{lon + radius_deg}"

        # Create parts of the query for each POI type
        type_queries = []
        for poi_type in poi_types:
            type_queries.append(f"node[{poi_type}]({bbox});")
            type_queries.append(f"way[{poi_type}]({bbox});")
            type_queries.append(f"relation[{poi_type}]({bbox});")

        query_parts = "\n".join(type_queries)
        query = f"""
        [out:json][timeout:25];
        (
            {query_parts}
        );
        out body;
        >;
        out skel qt;
        """

        try:
            logger.info(
                f"Querying Overpass API for POIs near ({lat}, {lon}) with radius {radius_km}km"
            )
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.OVERPASS_API,
                    data={"data": query},
                    headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"},
                    timeout=30.0,
                )
                response.raise_for_status()
                data = response.json()
                logger.info(
                    f"Successfully fetched {len(data.get('elements', []))} elements from Overpass API."
                )

                # Process the elements
                pois = []
                for element in data.get("elements", []):
                    if "tags" not in element:
                        continue

                    # Get the name from tags or use a default
                    name = element["tags"].get("name", f"Unnamed {element['type']}")

                    # Get coordinates (different for nodes, ways, and relations)
                    if element["type"] == "node":
                        lat = element.get("lat")
                        lon = element.get("lon")
                    elif "center" in element:
                        # For ways and relations, use the center point
                        lat = element["center"].get("lat")
                        lon = element["center"].get("lon")
                    else:
                        continue

                    if lat is None or lon is None:
                        continue

                    # Calculate distance from center
                    distance_km = great_circle((lat, lon), (lat, lon)).km

                    # Determine POI type
                    poi_type = "other"
                    for t in poi_types:
                        if t in element["tags"]:
                            poi_type = f"{t}_{element['tags'][t]}"
                            break

                    pois.append(
                        {
                            "id": element["id"],
                            "type": element["type"],
                            "poi_type": poi_type,
                            "name": name,
                            "lat": lat,
                            "lon": lon,
                            "distance_km": distance_km,
                            "tags": element["tags"],
                        }
                    )

                return pois

        except Exception as e:
            logger.error(f"Error fetching POIs from OSM: {str(e)}")
            return []

    async def get_population_density(self, lat: float, lon: float, radius_km: int = 5) -> float:
        """
        Estimate population density for an area.

        Note: This is a simplified estimation. For accurate data, consider using
        services like WorldPop or GHSL.
        """
        try:
            logger.info(f"Reverse geocoding for population density at ({lat}, {lon})")
            # First, get the area's administrative boundary
            location = await asyncio.to_thread(self.geolocator.reverse, f"{lat}, {lon}")
            if not location:
                logger.warning(f"Could not reverse geocode for ({lat}, {lon})")
                return 0.0

            # Get the area's population if available
            population = 0
            area_sq_km = 1.0  # Default to 1 km² if we can't determine area

            address = location.raw.get("address", {})
            if "population" in address:
                try:
                    population = int(address["population"])
                except (ValueError, TypeError):
                    pass

            # If we have population, try to get area
            if population > 0:
                # This is a very rough estimation
                # In a real app, you'd want to calculate the actual area
                # using the boundary data from OSM
                area_sq_km = 3.14 * (radius_km**2)  # πr² for circular area

            return population / area_sq_km if area_sq_km > 0 else 0.0

        except Exception as e:
            logger.error(f"Error estimating population density: {str(e)}")
            return 0.0


# Create a singleton instance
osm_service = OSMService()
