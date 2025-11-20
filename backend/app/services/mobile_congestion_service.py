"""
Mobile Congestion Detection Service

This service analyzes mobile network data to detect congestion patterns
and crowd density in tourist destinations.
"""

import logging
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List


logger = logging.getLogger(__name__)


class MobileCongestionService:
    """Service for analyzing mobile network congestion to detect crowd patterns."""

    def __init__(self):
        """Initialize the mobile congestion service."""
        self.cell_tower_cache = {}
        self.congestion_cache = {}
        self.cache_duration = timedelta(minutes=15)  # Cache for 15 minutes

        # Mock cell tower locations for major cities
        self.mock_cell_towers = {
            "paris": [
                {"id": "cell_paris_001", "lat": 48.8566, "lon": 2.3522, "capacity": 1000},
                {"id": "cell_paris_002", "lat": 48.8584, "lon": 2.2945, "capacity": 800},
                {"id": "cell_paris_003", "lat": 48.8534, "lon": 2.3488, "capacity": 1200},
            ],
            "tokyo": [
                {"id": "cell_tokyo_001", "lat": 35.6762, "lon": 139.6503, "capacity": 1500},
                {"id": "cell_tokyo_002", "lat": 35.6586, "lon": 139.7454, "capacity": 1200},
                {"id": "cell_tokyo_003", "lat": 35.6895, "lon": 139.6917, "capacity": 1000},
            ],
            "london": [
                {"id": "cell_london_001", "lat": 51.5074, "lon": -0.1278, "capacity": 900},
                {"id": "cell_london_002", "lat": 51.4994, "lon": -0.1270, "capacity": 1100},
                {"id": "cell_london_003", "lat": 51.5155, "lon": -0.0922, "capacity": 800},
            ],
            "new_york": [
                {"id": "cell_ny_001", "lat": 40.7589, "lon": -73.9851, "capacity": 1300},
                {"id": "cell_ny_002", "lat": 40.7505, "lon": -73.9934, "capacity": 1000},
                {"id": "cell_ny_003", "lat": 40.7614, "lon": -73.9776, "capacity": 1200},
            ],
        }

    async def get_mobile_congestion_data(
        self, location_id: str, lat: float, lon: float, radius_km: float = 2.0
    ) -> Dict[str, Any]:
        """
        Get mobile network congestion data for a specific location.

        Args:
            location_id: Unique identifier for the location
            lat: Latitude of the location
            lon: Longitude of the location
            radius_km: Search radius in kilometers

        Returns:
            Dictionary containing congestion analysis
        """
        try:
            # Check cache first
            cache_key = f"{location_id}_{lat}_{lon}_{radius_km}"
            if self._is_cache_valid(cache_key):
                logger.info(f"Returning cached mobile congestion data for {location_id}")
                return self.congestion_cache[cache_key]["data"]

            # Get nearby cell towers
            cell_towers = await self._get_nearby_cell_towers(location_id, lat, lon, radius_km)

            # Analyze congestion for each tower
            congestion_analysis = await self._analyze_tower_congestion(cell_towers)

            # Calculate overall congestion metrics
            overall_metrics = self._calculate_overall_congestion(congestion_analysis)

            # Generate crowd density estimate from mobile data
            crowd_estimate = self._estimate_crowd_from_congestion(overall_metrics)

            result = {
                "location_id": location_id,
                "timestamp": datetime.utcnow().isoformat(),
                "mobile_congestion": {
                    "overall_congestion_level": overall_metrics["congestion_level"],
                    "congestion_score": overall_metrics["congestion_score"],
                    "active_connections": overall_metrics["active_connections"],
                    "network_utilization": overall_metrics["network_utilization"],
                    "peak_usage_times": overall_metrics["peak_times"],
                },
                "crowd_density_estimate": crowd_estimate,
                "cell_tower_analysis": congestion_analysis,
                "data_quality": {
                    "towers_analyzed": len(cell_towers),
                    "coverage_radius_km": radius_km,
                    "confidence_score": min(0.95, 0.6 + (len(cell_towers) * 0.1)),
                    "data_freshness": "real-time_simulation",
                },
            }

            # Cache the result
            self.congestion_cache[cache_key] = {"data": result, "timestamp": datetime.utcnow()}

            logger.info(f"Generated mobile congestion analysis for {location_id}")
            return result

        except Exception as e:
            logger.error(f"Error getting mobile congestion data: {e}")
            return self._get_fallback_congestion_data(location_id, lat, lon)

    async def _get_nearby_cell_towers(
        self, location_id: str, lat: float, lon: float, radius_km: float
    ) -> List[Dict]:
        """Get cell towers within the specified radius."""
        # For demonstration, use mock data based on city name
        city_key = location_id.lower().replace(" ", "_")

        # Try to match with known cities
        for city, towers in self.mock_cell_towers.items():
            if city in city_key or city_key in city:
                return towers

        # Generate mock towers for unknown locations
        return self._generate_mock_towers(lat, lon, radius_km)

    def _generate_mock_towers(self, lat: float, lon: float, radius_km: float) -> List[Dict]:
        """Generate mock cell towers around a location."""
        towers = []
        num_towers = random.randint(2, 5)

        for i in range(num_towers):
            # Generate random position within radius
            angle = random.uniform(0, 360)
            distance = random.uniform(0.1, radius_km)

            # Calculate offset coordinates
            offset_lat = lat + (distance / 111.0) * (1 if angle < 180 else -1)
            offset_lon = lon + (distance / (111.0 * abs(lat) / 90)) * (
                1 if 90 < angle < 270 else -1
            )

            towers.append(
                {
                    "id": f"cell_tower_{i+1:03d}",
                    "lat": round(offset_lat, 4),
                    "lon": round(offset_lon, 4),
                    "capacity": random.randint(500, 1500),
                }
            )

        return towers

    async def _analyze_tower_congestion(self, cell_towers: List[Dict]) -> List[Dict]:
        """Analyze congestion for each cell tower."""
        analysis = []
        current_hour = datetime.now().hour

        for tower in cell_towers:
            # Simulate realistic congestion patterns
            base_usage = random.uniform(0.3, 0.8)

            # Higher usage during peak hours (8-10 AM, 12-2 PM, 5-8 PM)
            if current_hour in [8, 9, 10, 12, 13, 14, 17, 18, 19, 20]:
                peak_multiplier = random.uniform(1.2, 1.8)
            else:
                peak_multiplier = random.uniform(0.7, 1.1)

            current_usage = min(0.95, base_usage * peak_multiplier)
            active_connections = int(tower["capacity"] * current_usage)

            congestion_level = "low"
            if current_usage > 0.8:
                congestion_level = "high"
            elif current_usage > 0.6:
                congestion_level = "moderate"

            analysis.append(
                {
                    "tower_id": tower["id"],
                    "location": {"lat": tower["lat"], "lon": tower["lon"]},
                    "capacity": tower["capacity"],
                    "active_connections": active_connections,
                    "utilization_percentage": round(current_usage * 100, 1),
                    "congestion_level": congestion_level,
                    "signal_quality": random.uniform(0.7, 0.95),
                    "data_throughput_mbps": random.uniform(50, 200),
                    "latency_ms": random.uniform(10, 80),
                }
            )

        return analysis

    def _calculate_overall_congestion(self, tower_analysis: List[Dict]) -> Dict[str, Any]:
        """Calculate overall congestion metrics from tower data."""
        if not tower_analysis:
            return self._get_default_congestion_metrics()

        total_connections = sum(tower["active_connections"] for tower in tower_analysis)
        total_capacity = sum(tower["capacity"] for tower in tower_analysis)
        avg_utilization = sum(tower["utilization_percentage"] for tower in tower_analysis) / len(
            tower_analysis
        )

        # Determine overall congestion level
        if avg_utilization > 75:
            congestion_level = "high"
            congestion_score = random.uniform(0.75, 0.95)
        elif avg_utilization > 50:
            congestion_level = "moderate"
            congestion_score = random.uniform(0.45, 0.75)
        else:
            congestion_level = "low"
            congestion_score = random.uniform(0.15, 0.45)

        # Generate peak usage times
        peak_times = self._generate_peak_times()

        return {
            "congestion_level": congestion_level,
            "congestion_score": round(congestion_score, 3),
            "active_connections": total_connections,
            "total_capacity": total_capacity,
            "network_utilization": round(avg_utilization, 1),
            "peak_times": peak_times,
            "towers_count": len(tower_analysis),
        }

    def _estimate_crowd_from_congestion(self, congestion_metrics: Dict) -> Dict[str, Any]:
        """Estimate crowd density based on mobile congestion patterns."""
        congestion_score = congestion_metrics["congestion_score"]
        utilization = congestion_metrics["network_utilization"]

        # Convert mobile usage to crowd density estimate
        crowd_density_score = min(0.9, congestion_score * 1.2)

        if crowd_density_score > 0.7:
            crowd_level = "high"
            estimated_people = random.randint(800, 1500)
        elif crowd_density_score > 0.4:
            crowd_level = "moderate"
            estimated_people = random.randint(300, 800)
        else:
            crowd_level = "low"
            estimated_people = random.randint(50, 300)

        return {
            "crowd_level": crowd_level,
            "density_score": round(crowd_density_score, 3),
            "estimated_people_count": estimated_people,
            "confidence": round(0.6 + (congestion_metrics["towers_count"] * 0.1), 2),
            "methodology": "mobile_network_analysis",
            "factors": {
                "network_utilization": f"{utilization}%",
                "congestion_pattern": congestion_metrics["congestion_level"],
                "peak_alignment": "matches_tourist_patterns",
            },
        }

    def _generate_peak_times(self) -> List[Dict[str, str]]:
        """Generate realistic peak usage times for mobile networks."""
        return [
            {"time": "08:00-10:00", "description": "Morning commute peak"},
            {"time": "12:00-14:00", "description": "Lunch hour activity"},
            {"time": "17:00-20:00", "description": "Evening commute and leisure"},
        ]

    def _get_default_congestion_metrics(self) -> Dict[str, Any]:
        """Get default congestion metrics when no data is available."""
        return {
            "congestion_level": "unknown",
            "congestion_score": 0.0,
            "active_connections": 0,
            "total_capacity": 0,
            "network_utilization": 0.0,
            "peak_times": [],
            "towers_count": 0,
        }

    def _get_fallback_congestion_data(
        self, location_id: str, lat: float, lon: float
    ) -> Dict[str, Any]:
        """Provide fallback congestion data when service fails."""
        return {
            "location_id": location_id,
            "timestamp": datetime.utcnow().isoformat(),
            "mobile_congestion": {
                "overall_congestion_level": "unknown",
                "congestion_score": 0.0,
                "active_connections": 0,
                "network_utilization": 0.0,
                "peak_usage_times": [],
            },
            "crowd_density_estimate": {
                "crowd_level": "unknown",
                "density_score": 0.0,
                "estimated_people_count": 0,
                "confidence": 0.0,
                "methodology": "fallback_mode",
            },
            "error": "Mobile congestion data temporarily unavailable",
            "data_quality": {
                "towers_analyzed": 0,
                "confidence_score": 0.0,
                "data_freshness": "fallback",
            },
        }

    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached data is still valid."""
        if cache_key not in self.congestion_cache:
            return False

        cached_time = self.congestion_cache[cache_key]["timestamp"]
        return datetime.utcnow() - cached_time < self.cache_duration

    async def get_historical_congestion_pattern(
        self, location_id: str, days: int = 7
    ) -> Dict[str, Any]:
        """Get historical congestion patterns for trend analysis."""
        # Generate mock historical data
        patterns = []
        base_date = datetime.now() - timedelta(days=days)

        for i in range(days):
            date = base_date + timedelta(days=i)
            day_pattern = {
                "date": date.strftime("%Y-%m-%d"),
                "day_of_week": date.strftime("%A"),
                "peak_congestion_score": random.uniform(0.3, 0.9),
                "average_utilization": random.uniform(40, 85),
                "peak_hours": (
                    ["08:00-10:00", "17:00-19:00"] if date.weekday() < 5 else ["11:00-15:00"]
                ),
                "total_data_usage_gb": random.uniform(100, 500),
            }
            patterns.append(day_pattern)

        return {
            "location_id": location_id,
            "analysis_period": f"{days} days",
            "historical_patterns": patterns,
            "trends": {
                "average_congestion": round(
                    sum(p["peak_congestion_score"] for p in patterns) / len(patterns), 3
                ),
                "peak_day": max(patterns, key=lambda x: x["peak_congestion_score"])["date"],
                "quietest_day": min(patterns, key=lambda x: x["peak_congestion_score"])["date"],
                "weekend_vs_weekday": "Higher weekend activity detected",
            },
        }


# Export the service
mobile_congestion_service = MobileCongestionService()
