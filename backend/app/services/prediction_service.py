"""
Future Crowd Prediction Service

This service provides intelligent predictions for future crowd levels at destinations
based on seasonal patterns, events, weather forecasts, and historical data.
"""

import logging
import random
from datetime import date, datetime, timedelta
from typing import Dict, List, Tuple

from app.data.popular_cities import POPULAR_CITIES
from app.services.event_service import EventService
from app.services.osm_service import OSMService
from app.services.satellite_service import SatelliteComputerVisionService
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)


class PredictionService:
    """Service for generating future crowd predictions."""

    def __init__(self):
        self.osm_service = OSMService()
        self.weather_service = WeatherService()
        self.event_service = EventService()
        self.satellite_service = SatelliteComputerVisionService()

        # Seasonal multipliers for different months (1.0 = normal, >1.0 = busier)
        self.seasonal_patterns = {
            1: 0.7,  # January - Low season
            2: 0.8,  # February - Low season
            3: 0.9,  # March - Shoulder season
            4: 1.2,  # April - High season
            5: 1.3,  # May - High season
            6: 1.4,  # June - Peak season
            7: 1.5,  # July - Peak season
            8: 1.4,  # August - Peak season
            9: 1.2,  # September - High season
            10: 1.1,  # October - Shoulder season
            11: 0.9,  # November - Low season
            12: 1.1,  # December - Holiday season
        }

        # Day of week patterns (Monday=0, Sunday=6)
        self.day_patterns = {
            0: 0.9,  # Monday
            1: 0.9,  # Tuesday
            2: 0.9,  # Wednesday
            3: 1.0,  # Thursday
            4: 1.1,  # Friday
            5: 1.3,  # Saturday
            6: 1.2,  # Sunday
        }

        # Holiday periods that increase crowds
        self.holiday_periods = [
            (12, 20, 1, 5),  # Christmas/New Year (Dec 20 - Jan 5)
            (3, 15, 4, 15),  # Spring break season
            (7, 1, 8, 31),  # Summer vacation
            (11, 20, 11, 30),  # Thanksgiving week
        ]

    def get_location_density(self, location_id: str) -> str:
        """Get density level for a location."""
        # Normalize location name for comparison
        location_lower = location_id.lower().strip()

        # High density destinations (first ~20 items in the list)
        high_density = [
            "tokyo",
            "hong kong",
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
            "shibuya tokyo",
            "central hong kong",
            "las vegas strip",
            "disney world orlando",
            "piccadilly circus london",
            "champs-élysées paris",
        ]

        # Medium density destinations
        medium_density = [
            "paris",
            "london",
            "new york city",
            "barcelona",
            "rome",
            "amsterdam",
            "berlin",
            "madrid",
            "prague",
            "vienna",
            "budapest",
            "dublin",
            "edinburgh",
            "stockholm",
            "copenhagen",
            "oslo",
            "helsinki",
            "zurich",
            "geneva",
            "brussels",
            "lisbon",
            "milan",
            "florence",
            "naples",
            "athens",
        ]

        # Check if location matches any in our lists
        for city in POPULAR_CITIES:
            if city.lower() == location_lower:
                if city.lower() in high_density:
                    return "high"
                elif city.lower() in medium_density:
                    return "medium"
                else:
                    return "low"  # Everything else in POPULAR_CITIES is low density

        # Default to medium for unknown locations
        return "medium"

    def calculate_seasonal_factor(self, prediction_date: date) -> float:
        """Calculate seasonal crowd factor for the given date."""
        month = prediction_date.month
        base_factor = self.seasonal_patterns.get(month, 1.0)

        # Check if date falls in holiday periods
        holiday_factor = 1.0
        for start_month, start_day, end_month, end_day in self.holiday_periods:
            if self._is_in_holiday_period(
                prediction_date, start_month, start_day, end_month, end_day
            ):
                holiday_factor = 1.3
                break

        return base_factor * holiday_factor

    def calculate_day_factor(self, prediction_date: date) -> float:
        """Calculate day-of-week crowd factor."""
        day_of_week = prediction_date.weekday()
        return self.day_patterns.get(day_of_week, 1.0)

    def _is_in_holiday_period(
        self, target_date: date, start_month: int, start_day: int, end_month: int, end_day: int
    ) -> bool:
        """Check if target date falls within a holiday period."""
        if start_month <= end_month:
            # Same year period
            start = date(target_date.year, start_month, start_day)
            end = date(target_date.year, end_month, end_day)
            return start <= target_date <= end
        else:
            # Cross-year period (e.g., Christmas/New Year)
            start = date(target_date.year, start_month, start_day)
            end = date(target_date.year + 1, end_month, end_day)
            return target_date >= start or target_date <= date(target_date.year, end_month, end_day)

    def predict_weather_impact(self, location_id: str, prediction_date: date) -> Tuple[float, str]:
        """Predict weather impact on crowd levels."""
        # Mock weather prediction based on season and location
        month = prediction_date.month

        # Summer months - higher chance of good weather
        if 5 <= month <= 9:
            weather_score = random.uniform(0.7, 1.0)
            conditions = "pleasant" if weather_score > 0.8 else "variable"
        # Winter months - more variable weather
        elif month in [12, 1, 2]:
            weather_score = random.uniform(0.4, 0.8)
            conditions = "cold" if weather_score < 0.6 else "mild"
        # Shoulder seasons
        else:
            weather_score = random.uniform(0.6, 0.9)
            conditions = "moderate"

        return weather_score, conditions

    def predict_event_impact(
        self, location_id: str, prediction_date: date
    ) -> Tuple[float, List[str]]:
        """Predict event-based crowd impact."""
        # Mock event prediction - in real implementation, this would query event APIs
        event_factor = 1.0
        events = []

        # Simulate major events increasing crowds
        if random.random() < 0.1:  # 10% chance of major event
            event_factor = 1.5
            events.append(f"Major festival or event predicted for {prediction_date}")
        elif random.random() < 0.2:  # 20% chance of moderate event
            event_factor = 1.2
            events.append(f"Local event or exhibition expected around {prediction_date}")

        return event_factor, events

    async def predict_crowd_level(
        self,
        location_id: str,
        prediction_date: date,
        include_events: bool = True,
        include_weather: bool = True,
        include_seasonality: bool = True,
        include_satellite_cv: bool = True,
    ) -> Dict:
        """Generate comprehensive crowd prediction for a future date."""

        if prediction_date <= date.today():
            raise ValueError("Prediction date must be in the future")

        # Get base crowd level from location density
        density = self.get_location_density(location_id)
        base_crowd_levels = {"low": 0.25, "medium": 0.55, "high": 0.80}
        base_level = base_crowd_levels.get(density, 0.55)

        # Initialize factors
        factors = {
            "base_density": density,
            "seasonal_factor": 1.0,
            "day_factor": 1.0,
            "weather_factor": 1.0,
            "event_factor": 1.0,
            "cv_factor": 1.0,
            "weather_conditions": "unknown",
            "predicted_events": [],
            "satellite_cv_analysis": {},
        }

        # Calculate prediction factors
        predicted_level = base_level

        if include_seasonality:
            seasonal_factor = self.calculate_seasonal_factor(prediction_date)
            day_factor = self.calculate_day_factor(prediction_date)
            factors["seasonal_factor"] = seasonal_factor
            factors["day_factor"] = day_factor
            predicted_level *= seasonal_factor * day_factor

        if include_weather:
            weather_factor, weather_conditions = self.predict_weather_impact(
                location_id, prediction_date
            )
            factors["weather_factor"] = weather_factor
            factors["weather_conditions"] = weather_conditions
            predicted_level *= weather_factor

        if include_events:
            event_factor, events = self.predict_event_impact(location_id, prediction_date)
            factors["event_factor"] = event_factor
            factors["predicted_events"] = events
            predicted_level *= event_factor

        # 🆕 Add satellite computer vision analysis
        if include_satellite_cv:
            try:
                # Get location coordinates (mock for now - in production would geocode)
                lat, lon = self.get_location_coordinates(location_id)
                prediction_datetime = datetime.combine(prediction_date, datetime.now().time())

                # Run satellite computer vision analysis
                cv_analysis = self.satellite_service.analyze_location_crowding(
                    lat, lon, prediction_datetime
                )

                factors["cv_factor"] = cv_analysis["cv_factor"]
                factors["satellite_cv_analysis"] = {
                    "crowd_density": cv_analysis["crowd_density"],
                    "confidence": cv_analysis["confidence"],
                    "data_sources": cv_analysis["data_sources_used"],
                }

                predicted_level *= cv_analysis["cv_factor"]

            except Exception as e:
                logger.warning(f"Satellite CV analysis failed for {location_id}: {e}")
                factors["cv_factor"] = 1.0
                factors["satellite_cv_analysis"] = {"error": "Analysis unavailable"}

        # Normalize and categorize
        predicted_level = min(max(predicted_level, 0.0), 1.0)

        if predicted_level < 0.4:
            crowd_category = "low"
        elif predicted_level < 0.7:
            crowd_category = "medium"
        else:
            crowd_category = "high"

        # Calculate confidence based on prediction timeframe and data quality
        days_ahead = (prediction_date - date.today()).days
        base_confidence = (
            0.8
            if days_ahead <= 7
            else 0.7 if days_ahead <= 30 else 0.6 if days_ahead <= 90 else 0.4
        )

        # Enhance confidence with satellite CV analysis if available
        satellite_cv_confidence = factors.get("satellite_cv_analysis", {}).get("confidence", 0.0)
        if satellite_cv_confidence > 0:
            # Weighted average: base prediction confidence + satellite CV confidence
            confidence = (base_confidence * 0.7) + (satellite_cv_confidence * 0.3)
        else:
            confidence = base_confidence

        return {
            "predicted_level": predicted_level,
            "crowd_category": crowd_category,
            "confidence": confidence,
            "factors": factors,
            "days_ahead": days_ahead,
        }

    def generate_recommendations(
        self, crowd_category: str, prediction_date: date, factors: Dict
    ) -> List[str]:
        """Generate recommendations based on predicted crowd levels."""
        recommendations = []

        if crowd_category == "high":
            recommendations.extend(
                [
                    "Consider visiting on a weekday for lower crowds",
                    "Book accommodations and attractions well in advance",
                    "Plan to arrive early in the morning or later in the evening",
                    "Look for alternative, less crowded destinations nearby",
                ]
            )
        elif crowd_category == "medium":
            recommendations.extend(
                [
                    "Moderate crowds expected - book popular attractions in advance",
                    "Consider visiting early morning or late afternoon",
                    "Check for any special events that might increase crowds",
                ]
            )
        else:
            recommendations.extend(
                [
                    "Great time to visit with lower crowd levels expected",
                    "Excellent opportunity for photos and peaceful exploration",
                    "Many attractions may have shorter wait times",
                ]
            )

        # Add weather-specific recommendations
        if factors.get("weather_conditions") == "pleasant":
            recommendations.append("Excellent weather predicted - perfect for outdoor activities")
        elif factors.get("weather_conditions") == "cold":
            recommendations.append(
                "Cooler weather expected - pack warm clothing and consider indoor attractions"
            )

        # Add event-specific recommendations
        if factors.get("predicted_events"):
            recommendations.append(
                "Special events expected - check local event calendars for details"
            )

        return recommendations

    def suggest_alternative_dates(
        self, location_id: str, target_date: date, days_range: int = 14
    ) -> List[Dict]:
        """Suggest alternative dates with potentially lower crowd levels."""
        alternatives = []

        # Get the baseline score for the target date to compare against
        target_seasonal = self.calculate_seasonal_factor(target_date)
        target_day = self.calculate_day_factor(target_date)
        target_score = target_seasonal * target_day

        # If target score is already very low (< 0.9), expand search range
        search_range = days_range if target_score >= 0.9 else days_range * 2

        # Check dates within range
        for i in range(-search_range, search_range + 1):
            if i == 0:  # Skip the target date
                continue

            alt_date = target_date + timedelta(days=i)
            if alt_date <= date.today():  # Skip past dates
                continue

            # Quick prediction for alternative date
            seasonal_factor = self.calculate_seasonal_factor(alt_date)
            day_factor = self.calculate_day_factor(alt_date)

            # Simple scoring (lower is better)
            score = seasonal_factor * day_factor

            # Convert score to crowd level using adjusted thresholds for the factor ranges
            # Since factors range from ~0.8 to 1.95, adjust thresholds accordingly
            if score < 1.0:
                crowd_level = "low"
            elif score < 1.2:
                crowd_level = "moderate"
            else:
                crowd_level = "high"

            # Include dates that are better OR similar (for very low target scores)
            score_threshold = target_score if target_score >= 0.9 else target_score * 1.1

            if score <= score_threshold:
                recommendation = (
                    "Better"
                    if score < target_score
                    else "Similar" if score <= target_score * 1.05 else "Slightly Better"
                )

                alternatives.append(
                    {
                        "date": alt_date.isoformat(),
                        "day_name": alt_date.strftime("%A"),
                        "crowd_score": round(score, 2),
                        "crowd_level": crowd_level,
                        "recommendation": recommendation,
                    }
                )

        # If we still have no alternatives and target is very low, suggest some similar dates
        if not alternatives and target_score < 0.9:
            # Look for similar weekdays in a wider range
            for i in range(-30, 31):
                if i == 0:
                    continue

                alt_date = target_date + timedelta(days=i)
                if alt_date <= date.today():
                    continue

                # Only suggest similar weekdays
                if alt_date.weekday() in [0, 1, 2]:  # Monday, Tuesday, Wednesday
                    seasonal_factor = self.calculate_seasonal_factor(alt_date)
                    day_factor = self.calculate_day_factor(alt_date)
                    score = seasonal_factor * day_factor

                    if score <= target_score * 1.1:
                        crowd_level = "low" if score < 1.0 else "moderate"
                        alternatives.append(
                            {
                                "date": alt_date.isoformat(),
                                "day_name": alt_date.strftime("%A"),
                                "crowd_score": round(score, 2),
                                "crowd_level": crowd_level,
                                "recommendation": (
                                    "Similar (Low Season)"
                                    if score <= target_score
                                    else "Good Alternative"
                                ),
                            }
                        )

                    if len(alternatives) >= 5:
                        break

        # Sort by crowd score and return top 5
        alternatives.sort(key=lambda x: x["crowd_score"])
        return alternatives[:5]

    def get_location_coordinates(self, location_id: str) -> Tuple[float, float]:
        """
        Get latitude and longitude coordinates for a location.
        In production, this would use geocoding service or pre-stored coordinates.
        """
        # Mock coordinates for popular destinations
        coordinates = {
            "tokyo": (35.6762, 139.6503),
            "hong kong": (22.3193, 114.1694),
            "singapore": (1.3521, 103.8198),
            "paris": (48.8566, 2.3522),
            "london": (51.5074, -0.1278),
            "new york": (40.7128, -74.0060),
            "barcelona": (41.3851, 2.1734),
            "rome": (41.9028, 12.4964),
            "amsterdam": (52.3676, 4.9041),
            "berlin": (52.5200, 13.4050),
            "reykjavik": (64.1466, -21.9426),
            "mumbai": (19.0760, 72.8777),
            "bangkok": (13.7563, 100.5018),
            "seoul": (37.5665, 126.9780),
            "madrid": (40.4168, -3.7038),
            "prague": (50.0755, 14.4378),
            "vienna": (48.2082, 16.3738),
            "budapest": (47.4979, 19.0402),
            "dublin": (53.3498, -6.2603),
            "edinburgh": (55.9533, -3.1883),
            "stockholm": (59.3293, 18.0686),
            "copenhagen": (55.6761, 12.5683),
            "oslo": (59.9139, 10.7522),
            "helsinki": (60.1699, 24.9384),
            "zurich": (47.3769, 8.5417),
            "geneva": (46.2044, 6.1432),
            "brussels": (50.8503, 4.3517),
            "lisbon": (38.7223, -9.1393),
            "milan": (45.4642, 9.1900),
            "florence": (43.7696, 11.2558),
            "naples": (40.8518, 14.2681),
            "athens": (37.9838, 23.7275),
        }

        location_lower = location_id.lower().strip()
        return coordinates.get(location_lower, (40.7128, -74.0060))  # Default to NYC
