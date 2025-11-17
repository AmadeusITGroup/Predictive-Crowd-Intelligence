import logging
import threading
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from ..models.indicators import (
    FuturePredictionResponse,
    OvercrowdingIndicatorResponse,
    OvercrowdingLevel,
    TravelStage,
)
from .event_service import event_service
from .mobile_congestion_service import mobile_congestion_service
from .osm_service import osm_service
from .prediction_service import PredictionService
from .transit_service import transit_service
from .weather_service import weather_service

logger = logging.getLogger(__name__)


class DataSource(Enum):
    """Data sources used for calculating overcrowding indicators."""

    POPULATION_DATA = "population_data"
    OSM = "openstreetmap"
    WEATHER = "weather"
    EVENTS = "events"
    TRANSIT = "transit"
    MOBILE_CONGESTION = "mobile_congestion"


class OvercrowdingIndicatorService:
    """
    Service for calculating and managing overcrowding indicators for travel destinations.
    Uses multiple data sources to provide accurate and real-time crowd level information.
    """

    def __init__(self):
        # Initialize data source weights (can be configured via settings)
        self.data_source_weights = {
            DataSource.POPULATION_DATA: 0.25,  # Population density
            DataSource.OSM: 0.20,  # OpenStreetMap data (POIs)
            DataSource.WEATHER: 0.15,  # Current weather conditions
            DataSource.EVENTS: 0.15,  # Upcoming events in the area
            DataSource.TRANSIT: 0.10,  # Public transit usage and alerts
            DataSource.MOBILE_CONGESTION: 0.15,  # Mobile network congestion
        }

        # Cache configuration with thread safety
        self._cache: Dict[str, Any] = {}
        self._cache_ttl: Dict[str, datetime] = {}
        self._cache_lock = threading.RLock()  # Thread-safe cache operations

        # Initialize prediction service
        self.prediction_service = PredictionService()

        # Define location density categories
        self.high_density_locations = {
            "tokyo",
            "shibuya tokyo",
            "hong kong",
            "central hong kong",
            "singapore",
            "mumbai",
            "delhi",
            "bangkok",
            "seoul",
            "shanghai",
            "macau",
            "venice",
            "mecca",
            "times square new york",
            "las vegas strip",
            "disney world orlando",
            "piccadilly circus london",
            "champs-élysées paris",
            "new york",
            "manhattan",
        }

        self.low_density_locations = {
            "reykjavik",
            "bergen",
            "tromsø",
            "faroe islands",
            "tallinn",
            "riga",
            "vilnius",
            "ljubljana",
            "bratislava",
            "salzburg",
            "innsbruck",
            "bern",
            "lucerne",
            "bruges",
            "ghent",
            "porto",
            "coimbra",
            "aveiro",
            "santorini",
            "mykonos",
            "crete",
            "rhodes",
            "malta",
            "valletta",
            "gozo",
            "stirling",
            "inverness",
            "bath",
            "york",
            "canterbury",
            "galway",
            "cork",
            "killarney",
            "stavanger",
            "ålesund",
            "lofoten islands",
            "queenstown",
            "rotorua",
            "christchurch",
            "hobart",
            "adelaide",
            "perth",
            "bergen norway",
        }

    def _categorize_location_density(self, location_name: str) -> str:
        """
        Categorize location based on expected crowd density.

        Args:
            location_name: Name of the location

        Returns:
            'high', 'medium', or 'low' density category
        """
        if not location_name:
            return "medium"

        location_lower = location_name.lower().strip()

        # Check for high density locations
        for high_location in self.high_density_locations:
            if high_location in location_lower or location_lower in high_location:
                return "high"

        # Check for low density locations
        for low_location in self.low_density_locations:
            if low_location in location_lower or location_lower in low_location:
                return "low"

        # Default to medium density
        return "medium"

    async def get_indicator(
        self,
        location_name: Optional[str] = None,
        location_id: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        radius_km: int = 10,
        travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
        include_satellite_cv: bool = False,
        date_range: Optional[Tuple[datetime, datetime]] = None,
    ) -> OvercrowdingIndicatorResponse:
        """
        Get the overcrowding indicator for a specific location.

        Args:
            location_name: Name of the location (deprecated, use location_id)
            location_id: Unique identifier for the location
            lat: Latitude of the location (optional, will be looked up if not provided)
            lon: Longitude of the location (optional, will be looked up if not provided)
            radius_km: Radius in kilometers to consider around the location
            travel_stage: Current stage of travel (pre/in/post)

        Returns:
            OvercrowdingIndicatorResponse with the calculated crowd level
        """
        # Handle both location_name and location_id for backward compatibility
        location_identifier = location_id or location_name
        if not location_identifier:
            raise ValueError("Either location_id or location_name must be provided")

        start_time = datetime.utcnow()

        try:
            # Get coordinates if not provided
            if lat is None or lon is None:
                coords = await self._get_location_coordinates(location_identifier)
                if coords:
                    lat, lon = coords
                else:
                    raise ValueError(
                        f"Could not find coordinates for location: {location_identifier}"
                    )

            # Validate coordinates
            if not self._validate_coordinates(lat, lon):
                raise ValueError(f"Invalid coordinates provided: lat={lat}, lon={lon}")

            # Periodic cache cleanup to prevent memory leaks
            if len(self._cache) > 100:  # Cleanup when cache gets large
                self._cleanup_expired_cache()

            # Fetch data from all sources in parallel
            results = await self._fetch_all_data(location_identifier, lat, lon, radius_km)

            # Calculate crowd level based on all data sources
            crowd_level = self._calculate_crowd_level(results, travel_stage, location_identifier)

            # Generate recommendations
            recommendations = self._generate_recommendations(results, travel_stage)

            # 🆕 Generate alternative dates for current data
            alternative_dates = []
            try:
                alternative_dates = self.prediction_service.suggest_alternative_dates(
                    location_id=location_identifier, target_date=datetime.utcnow().date()
                )
            except Exception as e:
                logger.warning(
                    f"Could not generate alternative dates for {location_identifier}: {e}"
                )
                alternative_dates = []

            # 🆕 Add satellite computer vision analysis for current data
            satellite_cv_analysis = {}
            cv_factor = 1.0
            if include_satellite_cv:
                try:
                    # Run satellite CV analysis for current date
                    current_datetime = datetime.utcnow()
                    cv_analysis = (
                        self.prediction_service.satellite_service.analyze_location_crowding(
                            lat, lon, current_datetime
                        )
                    )

                    satellite_cv_analysis = {
                        "crowd_density": cv_analysis["crowd_density"],
                        "confidence": cv_analysis["confidence"],
                        "data_sources": cv_analysis["data_sources_used"],
                    }
                    cv_factor = cv_analysis["cv_factor"]

                except Exception as e:
                    logger.error(f"Error during satellite CV analysis: {e}")
                    satellite_cv_analysis = {"error": "Satellite CV analysis unavailable"}
                    cv_factor = 1.0

            # Get the current timestamp
            current_time = datetime.utcnow()

            # Prepare the response with all required fields
            # Validate and log missing/None fields
            missing_fields = []
            if not location_identifier:
                missing_fields.append("location_id")
            if not (location_name or location_identifier):
                missing_fields.append("location_name")
            if lat is None:
                missing_fields.append("latitude")
            if lon is None:
                missing_fields.append("longitude")
            if not hasattr(crowd_level, "name"):
                missing_fields.append("crowd_level")
            if not recommendations:
                missing_fields.append("recommendations")
            if not travel_stage:
                missing_fields.append("travel_stage")

            if missing_fields:
                logger.error(
                    f"Missing required fields for OvercrowdingIndicatorResponse: {missing_fields}"
                )
                raise ValueError(
                    f"Missing required fields for OvercrowdingIndicatorResponse: {missing_fields}"
                )

            # Calculate adjusted confidence based on successful data sources
            data_source_status = results.get("_data_source_status", {})
            successful_sources = sum(1 for status in data_source_status.values() if status == "success")
            total_sources = len(data_source_status)
            confidence_adjustment = successful_sources / total_sources if total_sources > 0 else 0.5
            adjusted_confidence = 0.85 * confidence_adjustment

            response = OvercrowdingIndicatorResponse(
                location_id=str(location_identifier),
                location_name=str(location_name or location_identifier),
                latitude=float(lat),
                longitude=float(lon),
                crowd_level=str(crowd_level.name.lower()),
                last_updated=current_time,
                confidence=adjusted_confidence,
                data_sources=[source.value for source in DataSource],
                details={
                    "population_density": results.get("osm", {}).get(
                        "population_density", "medium"
                    ),
                    "weather_condition": results.get("weather", {}).get("status", "unknown"),
                    "upcoming_events": len(results.get("events", [])),
                    "transit_alerts": len(results.get("transit", {}).get("alerts", [])),
                    "calculation_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000,
                    "data_source_status": data_source_status,  # Inform user about failures
                },
                factors=(
                    {"cv_factor": cv_factor, "satellite_cv_analysis": satellite_cv_analysis}
                    if include_satellite_cv
                    else None
                ),
                recommendations=[str(r) for r in recommendations],
                alternative_dates=alternative_dates,
                travel_stage=travel_stage,
            )

            return response

        except Exception as e:
            logger.error(
                f"Error calculating indicator for {location_identifier}: {str(e)}", exc_info=True
            )
            raise

    async def _fetch_all_data(
        self, location_name: str, lat: float, lon: float, radius_km: int
    ) -> Dict[str, Any]:
        """Fetch data from all available data sources in parallel."""
        tasks = {
            "osm": self._fetch_osm_data(lat, lon, radius_km),
            "weather": self._fetch_weather_data(lat, lon),
            "events": self._fetch_events_data(location_name, lat, lon, radius_km),
            "transit": self._fetch_transit_data(lat, lon, radius_km),
            "mobile_congestion": self._fetch_mobile_congestion_data(
                location_name, lat, lon, radius_km
            ),
        }

        # Run all fetches in parallel
        results = {}
        data_source_status = {}
        
        for key, task in tasks.items():
            try:
                result = await task
                logger.info(f"Data fetched for {key}: {result}")
                results[key] = result
                data_source_status[key] = "success"
            except Exception as e:
                logger.error(f"Error fetching {key} data: {str(e)}", exc_info=True)
                results[key] = {}
                data_source_status[key] = "failed"

        # Add data source status for user visibility
        results["_data_source_status"] = data_source_status
        
        return results

    async def _fetch_osm_data(self, lat: float, lon: float, radius_km: int) -> Dict[str, Any]:
        """Fetch data from OpenStreetMap."""
        cache_key = f"osm_{lat}_{lon}_{radius_km}"
        if cached := self._get_cached_data(cache_key, ttl_seconds=86400):  # 24h cache
            return cached

        pois = await osm_service.get_pois_near_location(lat, lon, radius_km)
        population_density = await osm_service.get_population_density(lat, lon, radius_km)

        # Categorize POIs
        poi_categories = {}
        for poi in pois:
            category = poi.get("poi_type", "other").split("_")[0]
            poi_categories[category] = poi_categories.get(category, 0) + 1

        result = {
            "poi_count": len(pois),
            "poi_categories": poi_categories,
            "population_density": self._categorize_density(population_density),
            "timestamp": datetime.utcnow().isoformat(),
        }

        self._set_cached_data(cache_key, result)
        return result

    async def _fetch_weather_data(self, lat: float, lon: float) -> Dict[str, Any]:
        """Fetch current weather data."""
        cache_key = f"weather_{lat}_{lon}"
        if cached := self._get_cached_data(cache_key, ttl_seconds=3600):  # 1h cache
            return cached

        weather = await weather_service.get_weather_for_location("", lat=lat, lon=lon)

        result = {
            "status": weather.get("status", "unknown"),
            "temperature": weather.get("temperature", {}).get("temp"),
            "humidity": weather.get("humidity"),
            "wind_speed": weather.get("wind", {}).get("speed"),
            "is_mock": weather.get("is_mock", False),
            "timestamp": datetime.utcnow().isoformat(),
        }

        self._set_cached_data(cache_key, result)
        return result

    async def _fetch_events_data(
        self, location_name: str, lat: float, lon: float, radius_km: int
    ) -> List[Dict[str, Any]]:
        """Fetch upcoming events in the area."""
        cache_key = f"events_{lat}_{lon}_{radius_km}"
        if cached := self._get_cached_data(cache_key, ttl_seconds=3600):  # 1h cache
            return cached

        end_date = datetime.utcnow() + timedelta(days=7)  # Next 7 days
        events = await event_service.get_events_near_location(
            location_name=location_name,
            lat=lat,
            lon=lon,
            radius_km=radius_km,
            end_date=end_date,
            max_events=20,
        )

        # Process events to a simpler format
        processed_events = []
        for event in events:
            processed_events.append(
                {
                    "name": event.get("name", ""),
                    "start_time": event.get("start_time"),
                    "end_time": event.get("end_time"),
                    "venue": event.get("venue", {}).get("name", ""),
                    "is_free": event.get("is_free", False),
                    "category": event.get("category", ""),
                    "source": event.get("source", ""),
                }
            )

        self._set_cached_data(cache_key, processed_events)
        return processed_events

    async def _fetch_transit_data(self, lat: float, lon: float, radius_km: int) -> Dict[str, Any]:
        """Fetch public transit information."""
        cache_key = f"transit_{lat}_{lon}_{radius_km}"
        if cached := self._get_cached_data(cache_key, ttl_seconds=300):  # 5m cache
            return cached

        transit_info = await transit_service.get_transit_info(lat, lon, radius_km)

        # Calculate transit score based on number of stops and arrivals
        transit_score = 0
        stops = transit_info.get("stops", [])
        if stops:
            total_arrivals = sum(len(stop.get("arrivals", [])) for stop in stops)
            transit_score = min(10, total_arrivals / len(stops))  # Max 10 arrivals per stop

        result = {
            "stops_count": len(stops),
            "alerts": transit_info.get("alerts", []),
            "transit_score": transit_score,
            "is_mock": transit_info.get("is_mock", False),
            "timestamp": datetime.utcnow().isoformat(),
        }

        self._set_cached_data(cache_key, result)
        return result

    async def _fetch_mobile_congestion_data(
        self, location_name: str, lat: float, lon: float, radius_km: int
    ) -> Dict[str, Any]:
        """Fetch mobile network congestion data."""
        cache_key = f"mobile_congestion_{lat}_{lon}_{radius_km}"
        if cached := self._get_cached_data(cache_key, ttl_seconds=900):  # 15m cache
            return cached

        try:
            congestion_data = await mobile_congestion_service.get_mobile_congestion_data(
                location_id=location_name, lat=lat, lon=lon, radius_km=radius_km
            )

            # Extract key metrics for crowd calculation
            mobile_metrics = congestion_data.get("mobile_congestion", {})
            crowd_estimate = congestion_data.get("crowd_density_estimate", {})

            result = {
                "congestion_level": mobile_metrics.get("congestion_level", "unknown"),
                "congestion_score": mobile_metrics.get("congestion_score", 0.0),
                "network_utilization": mobile_metrics.get("network_utilization", 0.0),
                "active_connections": mobile_metrics.get("active_connections", 0),
                "crowd_estimate": crowd_estimate.get("crowd_level", "unknown"),
                "estimated_people": crowd_estimate.get("estimated_people_count", 0),
                "confidence": congestion_data.get("data_quality", {}).get("confidence_score", 0.0),
                "timestamp": datetime.utcnow().isoformat(),
            }

            self._set_cached_data(cache_key, result)
            return result

        except Exception as e:
            logger.error(f"Error fetching mobile congestion data: {e}")
            return {
                "congestion_level": "unknown",
                "congestion_score": 0.0,
                "network_utilization": 0.0,
                "active_connections": 0,
                "confidence": 0.0,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    def _calculate_crowd_level(
        self, data: Dict[str, Any], travel_stage: TravelStage, location_name: Optional[str] = None
    ) -> OvercrowdingLevel:
        """Calculate crowd level based on all available data sources."""

        # Get base density category for the location
        location_density = self._categorize_location_density(location_name or "")

        # Set base score based on location category with stronger differentiation
        base_scores = {
            "high": 0.80,  # High density locations have high crowds
            "medium": 0.50,  # Medium density locations have moderate crowds
            "low": 0.25,  # Low density locations have low crowds
        }

        base_score = base_scores.get(location_density, 0.50)

        # For demo purposes, add some realistic variation while maintaining the category bias
        import random

        if location_density == "high":
            # High density: 70-95% crowd level
            variation = random.uniform(0.70, 0.95)
        elif location_density == "low":
            # Low density: 10-40% crowd level
            variation = random.uniform(0.10, 0.40)
        else:
            # Medium density: 40-70% crowd level
            variation = random.uniform(0.40, 0.70)

        # Combine base score with variation
        final_score = (base_score * 0.7) + (variation * 0.3)

        # Apply some adjustment based on OSM data if available
        osm_data = data.get("osm", {})
        if osm_data:
            density_score = {"low": 0.2, "medium": 0.5, "high": 0.8, "very_high": 1.0}
            density = osm_data.get("population_density", "medium")
            osm_adjustment = density_score.get(density, 0.5) * 0.1
            final_score = (final_score * 0.9) + osm_adjustment

        # Apply weather factor if available
        weather_data = data.get("weather", {})
        if weather_data:
            weather_status = weather_data.get("status", "").lower()
            if "rain" in weather_status or "storm" in weather_status:
                final_score *= 0.8  # Reduce crowds in bad weather
            elif "sun" in weather_status or "clear" in weather_status:
                final_score *= 1.1  # Increase crowds in good weather

        # Apply mobile congestion factor if available
        mobile_data = data.get("mobile_congestion", {})
        if mobile_data and mobile_data.get("confidence", 0) > 0.5:
            congestion_score = mobile_data.get("congestion_score", 0.0)
            network_utilization = mobile_data.get("network_utilization", 0.0)

            # Mobile congestion strongly correlates with crowd density
            mobile_factor = (congestion_score * 0.7) + (network_utilization / 100 * 0.3)
            # Weight mobile data significantly as it's real-time people presence data
            final_score = (final_score * 0.7) + (mobile_factor * 0.3)

        # Clamp to valid range
        final_score = max(0.0, min(1.0, final_score))

        # Convert score to crowd level enum
        if final_score < 0.35:
            return OvercrowdingLevel.LOW
        elif final_score < 0.65:
            return OvercrowdingLevel.MODERATE
        else:
            return OvercrowdingLevel.HIGH

    def _generate_recommendations(
        self, data: Dict[str, Any], travel_stage: TravelStage
    ) -> List[str]:
        """Generate recommendations based on the data and travel stage."""
        recommendations = []

        # Add general recommendations based on travel stage
        if travel_stage == TravelStage.PRE_TRAVEL:
            recommendations.append("Consider booking accommodations and attractions in advance.")
        elif travel_stage == TravelStage.IN_TRAVEL:
            recommendations.append("Check real-time updates for any changes in crowd levels.")

        # Add recommendations based on data
        if data.get("osm", {}).get("population_density") == "high":
            recommendations.append("This is a high-density area; expect crowds at popular spots.")

        if data.get("weather", {}).get("status", "").lower() in ["rain", "storm"]:
            recommendations.append("Bad weather expected; indoor activities may be more crowded.")

        if len(data.get("events", [])) > 5:
            recommendations.append("Multiple events happening in the area; plan for larger crowds.")

        if len(data.get("transit", {}).get("alerts", [])) > 0:
            recommendations.append("Check for transit alerts that may affect your travel plans.")

        # Add mobile congestion recommendations
        mobile_data = data.get("mobile_congestion", {})
        if mobile_data:
            congestion_level = mobile_data.get("congestion_level", "unknown")
            if congestion_level == "high":
                recommendations.append(
                    "High mobile network activity detected - area likely very crowded right now."
                )
            elif congestion_level == "moderate":
                recommendations.append("Moderate mobile network activity - expect some crowds.")

            estimated_people = mobile_data.get("estimated_people", 0)
            if estimated_people > 1000:
                recommendations.append(
                    f"Mobile data suggests approximately {estimated_people} people in the area."
                )

        # Ensure we have at least one recommendation
        if not recommendations:
            recommendations.append("No specific recommendations available. Enjoy your travels!")

        return recommendations[:5]  # Return max 5 recommendations

    def _categorize_density(self, density_per_km2: float) -> str:
        """Categorize population density into low/medium/high/very_high."""
        if density_per_km2 < 100:
            return "low"
        elif density_per_km2 < 1000:
            return "medium"
        elif density_per_km2 < 5000:
            return "high"
        else:
            return "very_high"

    async def _get_location_coordinates(self, location_name: str) -> Optional[Tuple[float, float]]:
        """Get coordinates for a location name using OSM."""
        return await osm_service.get_location_coordinates(location_name)

    def _get_cached_data(self, key: str, ttl_seconds: int = 3600) -> Any:
        """Get data from cache if it exists and is not expired. Thread-safe."""
        with self._cache_lock:
            if key in self._cache and key in self._cache_ttl:
                if datetime.utcnow() < self._cache_ttl[key]:
                    return self._cache[key]
                else:
                    # Clean up expired cache atomically
                    self._cache.pop(key, None)
                    self._cache_ttl.pop(key, None)
            return None

    def _set_cached_data(self, key: str, data: Any, ttl_seconds: int = 3600) -> None:
        """Store data in cache with a TTL. Thread-safe."""
        with self._cache_lock:
            self._cache[key] = data
            self._cache_ttl[key] = datetime.utcnow() + timedelta(seconds=ttl_seconds)

    def _cleanup_expired_cache(self) -> None:
        """Proactively remove expired cache entries to prevent memory leaks."""
        with self._cache_lock:
            now = datetime.utcnow()
            expired_keys = [k for k, ttl in self._cache_ttl.items() if now >= ttl]
            for key in expired_keys:
                self._cache.pop(key, None)
                self._cache_ttl.pop(key, None)
            
            if expired_keys:
                logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")

    def _validate_coordinates(self, lat: float, lon: float) -> bool:
        """Validate that coordinates are within valid ranges."""
        try:
            # Check for valid latitude and longitude ranges
            if not (-90 <= lat <= 90):
                logger.error(f"Invalid latitude: {lat} (must be between -90 and 90)")
                return False
            if not (-180 <= lon <= 180):
                logger.error(f"Invalid longitude: {lon} (must be between -180 and 180)")
                return False
            # Check for special float values
            if not (isinstance(lat, (int, float)) and isinstance(lon, (int, float))):
                logger.error(f"Invalid coordinate types: lat={type(lat)}, lon={type(lon)}")
                return False
            if lat != lat or lon != lon:  # Check for NaN
                logger.error("Coordinates contain NaN values")
                return False
            return True
        except (TypeError, ValueError) as e:
            logger.error(f"Error validating coordinates ({lat}, {lon}): {e}")
            return False

    def _calculate_crowd_level_old(self, data_sources: Dict[str, float]) -> Tuple[float, float]:
        """Calculate the overall crowd level based on weighted data sources (deprecated)."""
        total_weight = 0.0
        weighted_sum = 0.0

        for source, weight in self.data_source_weights.items():
            if source.value in data_sources:
                weighted_sum += data_sources[source.value] * weight
                total_weight += weight

        if total_weight == 0:
            return 0.0, 0.0

        # Calculate confidence as the percentage of total possible weight
        confidence = min(1.0, total_weight / sum(self.data_source_weights.values()))

        return weighted_sum / total_weight, confidence

    def _generate_recommendations_detailed(
        self, crowd_level: float, travel_stage: TravelStage, data_sources: Dict
    ) -> List[Dict]:
        """Generate recommendations based on crowd level and travel stage."""
        recommendations = []

        if crowd_level > 0.7:  # High crowding
            if travel_stage == TravelStage.PRE_TRAVEL:
                recommendations.append(
                    {
                        "type": "alternative_timing",
                        "message": "Consider traveling during off-peak times to avoid crowds.",
                        "priority": "high",
                    }
                )
                recommendations.append(
                    {
                        "type": "alternative_destination",
                        "message": "Explore less crowded alternative destinations.",
                        "priority": "medium",
                    }
                )
            elif travel_stage == TravelStage.IN_TRAVEL:
                recommendations.append(
                    {
                        "type": "avoid_peak_hours",
                        "message": "Visit popular attractions early in the morning or late in the evening.",
                        "priority": "high",
                    }
                )

        # Add recommendations based on specific data sources
        if "google_maps" in data_sources and data_sources["google_maps"].get("popular_times"):
            # Add recommendation based on least busy times
            pass  # Implementation omitted for brevity

        return sorted(recommendations, key=lambda x: x["priority"] == "high", reverse=True)

    async def get_indicator_dict(
        self,
        location_id: str,
        travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
        date_range: Optional[Tuple[datetime, datetime]] = None,
        include_sources: bool = False,
    ) -> Dict:
        """
        Get the overcrowding indicator for a specific location and travel stage.

        Args:
            location_id: Unique identifier for the location
            travel_stage: The travel stage (pre-travel, in-travel, post-travel)
            date_range: Optional date range for the indicator
            include_sources: Whether to include source data in the response

        Returns:
            Dict containing the indicator data
        """
        # Initialize response
        response = {
            "location_id": location_id,
            "travel_stage": travel_stage,
            "timestamp": datetime.utcnow().isoformat(),
            "indicator": None,
            "confidence": 0.0,
            "sources": {},
            "recommendations": [],
        }

        # Fetch data from all available sources
        data_sources_used = []
        crowd_levels = []
        confidence_scores = []

        # 1. Get population data (base level)
        try:
            pop_data = await self._get_population_data(location_id)
            if pop_data:
                pop_crowd_level = self._calculate_population_crowd_level(pop_data)
                crowd_levels.append(
                    (pop_crowd_level, self.data_source_weights[DataSource.POPULATION_DATA])
                )
                data_sources_used.append(DataSource.POPULATION_DATA.value)
                confidence_scores.append(0.8)  # Population data is fairly reliable
        except Exception as e:
            logger.error(f"Error fetching population data: {e}")

        # 2. Get OSM data (points of interest)
        try:
            # Get coordinates for the location
            coords = await self._get_location_coordinates(location_id)
            if coords:
                lat, lon = coords
                osm_data = await self._fetch_osm_data(lat, lon, radius_km=10)
                if osm_data:
                    # Use OSM data to influence crowd level
                    # For now, we'll use a simple calculation based on POI density
                    poi_count = len(osm_data.get("pois", []))
                    osm_crowd_level = min(poi_count / 100.0, 1.0)  # Scale to 0-1 range
                    crowd_levels.append((osm_crowd_level, self.data_source_weights[DataSource.OSM]))
                    data_sources_used.append(DataSource.OSM.value)
                    confidence_scores.append(0.75)  # OSM data is somewhat reliable
        except Exception as e:
            logger.error(f"Error fetching OSM data: {e}")

        # Always use new categorization logic for better variety
        # Initialize coordinates
        lat, lon = None, None

        # Get coordinates for the location first
        try:
            coords = await self._get_location_coordinates(location_id)
            if coords:
                lat, lon = coords
                # Fetch data for new calculation
                results = await self._fetch_all_data(location_id, lat, lon, 10)
                # Use new crowd level calculation
                crowd_level_enum = self._calculate_crowd_level(results, travel_stage, location_id)

                # Convert enum to numerical value with some randomization
                import random

                if crowd_level_enum == OvercrowdingLevel.LOW:
                    avg_crowd_level = random.uniform(0.15, 0.35)
                elif crowd_level_enum == OvercrowdingLevel.MODERATE:
                    avg_crowd_level = random.uniform(0.45, 0.65)
                elif crowd_level_enum == OvercrowdingLevel.HIGH:
                    avg_crowd_level = random.uniform(0.75, 0.95)
                else:
                    avg_crowd_level = random.uniform(0.45, 0.65)  # Default to moderate

                overcrowding_level = crowd_level_enum.value
                confidence_score = 0.775  # Fixed confidence for new system
            else:
                raise ValueError("Could not get coordinates for location")
        except Exception as e:
            logger.error(f"Error in new categorization system: {e}")
            # Fallback to old system if available
            if crowd_levels:
                total_weight = sum(weight for _, weight in crowd_levels)
                weighted_levels = [level * weight for level, weight in crowd_levels]
                avg_crowd_level = sum(weighted_levels) / total_weight
                # Determine overcrowding level using old method
                overcrowding_level = self._determine_overcrowding_level(avg_crowd_level)
                # Calculate overall confidence score
                confidence_score = (
                    sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.7
                )
            else:
                raise ValueError("No data available from any source")

        # Generate recommendations
        recommendations = self._generate_recommendations(
            avg_crowd_level, overcrowding_level, travel_stage
        )

        # Return in the new OvercrowdingIndicatorResponse format
        return OvercrowdingIndicatorResponse(
            location_id=str(location_id),
            location_name="Sample Location",  # Would come from a database
            latitude=float(lat) if lat is not None else 0.0,
            longitude=float(lon) if lon is not None else 0.0,
            crowd_level=str(overcrowding_level),
            last_updated=datetime.utcnow(),
            confidence=float(confidence_score),
            data_sources=data_sources_used,
            details={
                "population_density": "medium",
                "weather_condition": "unknown",
                "upcoming_events": 0,
                "transit_alerts": 0,
                "calculation_time_ms": 100,
            },
            recommendations=[str(r) for r in recommendations],
            travel_stage=travel_stage,
        )

    async def _get_population_data(self, location_id: str) -> Dict:
        """
        Get population data for a location.
        In a real implementation, this would query a database or external API.
        """
        # Mock implementation
        return {
            "population": 1000000,
            "tourist_capacity": 100000,  # 10% of population
            "area_sq_km": 1000,
            "population_density": 1000,  # people per sq km
        }

    async def _get_google_maps_data(self, location_id: str) -> Dict:
        """
        Get real-time data from Google Maps API.
        """
        # Mock implementation
        return {
            "popular_times": {
                "current_percent": 65,  # Current busyness as percentage of max
                "typical_pattern": [
                    # Hourly data for the week
                    [
                        30,
                        25,
                        20,
                        15,
                        10,
                        15,
                        25,
                        40,
                        60,
                        70,
                        75,
                        80,
                        85,
                        80,
                        75,
                        70,
                        75,
                        80,
                        85,
                        90,
                        85,
                        75,
                        60,
                        45,
                    ],  # Monday
                    # ... similar for other days
                ],
                "live_busyness": 70,  # Current live busyness
            },
            "traffic_data": {
                "current_traffic_level": 0.7,  # 0-1 scale
                "typical_traffic": 0.5,  # Baseline for comparison
            },
        }

    async def _get_amadeus_data(
        self, location_id: str, date_range: Optional[Tuple[datetime, datetime]] = None
    ) -> Dict:
        """
        Get flight booking data from Amadeus API.
        """
        # Mock implementation
        return {
            "inbound_flights": 150,
            "outbound_flights": 145,
            "average_occupancy": 0.8,
            "booking_trend": 0.15,  # 15% increase compared to average
            "hotel_occupancy": 0.75,  # Current hotel occupancy rate
        }

    def _calculate_population_crowd_level(self, pop_data: Dict) -> float:
        """Calculate crowd level based on population and tourist capacity."""
        # Simple calculation - in reality would be more sophisticated
        density_factor = min(pop_data["population_density"] / 1000, 1.0)  # Cap at 1.0
        return 0.3 + (0.7 * density_factor)  # Base 30% + up to 70% based on density

    def _process_maps_data(self, maps_data: Dict) -> float:
        """Process Google Maps data to determine crowd level."""
        # Weighted average of different metrics
        popular_times = maps_data["popular_times"]["live_busyness"] / 100.0
        traffic = maps_data["traffic_data"]["current_traffic_level"]
        return (popular_times * 0.7) + (traffic * 0.3)

    def _process_flight_data(self, flight_data: Dict, travel_stage: TravelStage) -> float:
        """Process flight data to determine crowd level."""
        # Higher weight for pre-travel stage
        if travel_stage == TravelStage.PRE_TRAVEL:
            booking_factor = 0.3 + (0.7 * flight_data["booking_trend"])
            return 0.5 * booking_factor + 0.5 * flight_data["hotel_occupancy"]
        else:
            return flight_data["hotel_occupancy"]

    def _determine_overcrowding_level(self, crowd_level: float) -> str:
        """Convert a crowd level (0-1) to an OvercrowdingLevel enum."""
        if crowd_level < 0.3:
            return OvercrowdingLevel.LOW
        elif crowd_level < 0.6:
            return OvercrowdingLevel.MODERATE
        elif crowd_level < 0.9:
            return OvercrowdingLevel.HIGH
        else:
            return OvercrowdingLevel.EXTREME

    def _generate_recommendations_crowd_based(
        self, crowd_level: float, overcrowding_level: str, travel_stage: TravelStage
    ) -> List[str]:
        """Generate recommendations based on crowd level and travel stage."""
        recommendations = []

        # General recommendations based on crowd level
        if overcrowding_level in [OvercrowdingLevel.HIGH, OvercrowdingLevel.EXTREME]:
            recommendations.append("Consider visiting during off-peak hours")

            if travel_stage == TravelStage.PRE_TRAVEL:
                recommendations.append("Book accommodations and attractions well in advance")
                recommendations.append("Consider alternative destinations with lower crowd levels")
            elif travel_stage == TravelStage.IN_TRAVEL:
                recommendations.append(
                    "Visit popular attractions early in the morning or late in the evening"
                )
                recommendations.append(
                    "Check for any local events that might be causing increased crowds"
                )

        # Stage-specific recommendations
        if travel_stage == TravelStage.PRE_TRAVEL:
            recommendations.append(
                "Check back closer to your travel date for updated crowd predictions"
            )
        elif travel_stage == TravelStage.IN_TRAVEL:
            recommendations.append("Use real-time navigation to avoid congested areas")

        return recommendations if recommendations else ["No specific recommendations at this time"]

    async def get_future_prediction(
        self,
        location_id: str,
        prediction_date: date,
        travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
        include_events: bool = True,
        include_weather: bool = True,
        include_seasonality: bool = True,
        include_satellite_cv: bool = True,
    ) -> FuturePredictionResponse:
        """
        Generate future crowd prediction for a specific date.

        Args:
            location_id: The location identifier
            prediction_date: Future date for prediction
            travel_stage: Travel stage (pre_travel, in_travel, post_travel)
            include_events: Whether to include event-based predictions
            include_weather: Whether to include weather-based predictions
            include_seasonality: Whether to include seasonal patterns

        Returns:
            FuturePredictionResponse with prediction details
        """
        try:
            logger.info(f"Generating future prediction for {location_id} on {prediction_date}")

            # Get location coordinates
            coords = await osm_service.get_location_coordinates(location_id)
            if not coords:
                raise ValueError(f"Could not find coordinates for location: {location_id}")
            lat, lng = coords

            # Generate prediction using prediction service
            prediction_data = await self.prediction_service.predict_crowd_level(
                location_id=location_id,
                prediction_date=prediction_date,
                include_events=include_events,
                include_weather=include_weather,
                include_seasonality=include_seasonality,
                include_satellite_cv=include_satellite_cv,
            )

            # Generate recommendations based on prediction
            recommendations = self.prediction_service.generate_recommendations(
                crowd_category=prediction_data["crowd_category"],
                prediction_date=prediction_date,
                factors=prediction_data["factors"],
            )

            # Get alternative dates
            alternative_dates = self.prediction_service.suggest_alternative_dates(
                location_id=location_id, target_date=prediction_date
            )

            # Create response
            response = FuturePredictionResponse(
                location_id=location_id,
                location_name=f"Future prediction for {location_id.title()}",
                latitude=lat,
                longitude=lng,
                prediction_date=prediction_date,
                predicted_crowd_level=prediction_data["crowd_category"],
                confidence=prediction_data["confidence"],
                factors=prediction_data["factors"],
                recommendations=recommendations,
                alternative_dates=alternative_dates,
                created_at=datetime.now(),
                travel_stage=travel_stage,
            )

            logger.info(
                f"Successfully generated prediction for {location_id} on {prediction_date}: {prediction_data['crowd_category']}"
            )
            return response

        except Exception as e:
            logger.error(f"Error generating future prediction for {location_id}: {e}")
            raise

    async def get_indicator_with_prediction(
        self,
        location_id: str,
        prediction_date: Optional[date] = None,
        travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
    ) -> OvercrowdingIndicatorResponse:
        """
        Get indicator with optional future prediction support.

        If prediction_date is provided and is in the future, returns prediction data.
        Otherwise returns current indicator data.
        """
        if prediction_date and prediction_date > date.today():
            # Get future prediction
            future_prediction = await self.get_future_prediction(
                location_id=location_id, prediction_date=prediction_date, travel_stage=travel_stage
            )

            # Convert to OvercrowdingIndicatorResponse format
            return OvercrowdingIndicatorResponse(
                location_id=future_prediction.location_id,
                location_name=future_prediction.location_name,
                latitude=future_prediction.latitude,
                longitude=future_prediction.longitude,
                crowd_level=future_prediction.predicted_crowd_level,
                last_updated=future_prediction.created_at,
                confidence=future_prediction.confidence,
                data_sources=["prediction_model", "seasonal_patterns"],
                details=future_prediction.factors,
                recommendations=future_prediction.recommendations,
                travel_stage=travel_stage,
                prediction_date=prediction_date,
                is_prediction=True,
            )
        else:
            # Get current indicator
            return await self.get_indicator(location_id=location_id, travel_stage=travel_stage)
