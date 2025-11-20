"""
Travel Booking Service

This service collects and analyzes travel booking data from various sources
to provide insights into destination overcrowding based on booking patterns.
"""

import logging
import random
from datetime import date, datetime
from typing import List

from app.models.indicators import (
    BookingDataRequest,
    BookingMetric,
    BookingType,
    TravelBookingData,
)

logger = logging.getLogger(__name__)


class TravelBookingService:
    """Service for collecting and analyzing travel booking data."""

    def __init__(self):
        """Initialize the travel booking service."""
        self.data_sources = {
            BookingType.HOTEL: ["Booking.com", "Hotels.com", "Expedia", "Amadeus"],
            BookingType.FLIGHT: ["Amadeus", "Skyscanner", "Google Flights", "IATA"],
            BookingType.TRAIN: ["Trainline", "SNCF", "DB", "Regional APIs"],
            BookingType.CAB_RENTAL: ["Uber", "Lyft", "Local Taxi APIs"],
            BookingType.CAR_RENTAL: ["Hertz", "Avis", "Enterprise", "Budget"],
            BookingType.ATTRACTION: ["GetYourGuide", "Viator", "TripAdvisor"],
            BookingType.RESTAURANT: ["OpenTable", "Resy", "Local Booking Systems"],
        }

    async def get_booking_data(self, request: BookingDataRequest) -> TravelBookingData:
        """
        Collect comprehensive booking data for a location.

        Args:
            request: BookingDataRequest with location and preferences

        Returns:
            TravelBookingData with comprehensive booking analysis
        """
        logger.info(f"Collecting booking data for {request.location_id}")

        # Determine target date
        target_date = request.target_date or date.today()

        # Determine which booking types to analyze
        booking_types = request.booking_types or list(BookingType)

        # Collect metrics for each booking type
        booking_metrics = []
        for booking_type in booking_types:
            metric = await self._get_booking_metric(
                request.location_id,
                booking_type,
                target_date,
                request.include_trends,
                request.include_price_analysis,
            )
            booking_metrics.append(metric)

        # Calculate overall booking pressure
        overall_pressure = self._calculate_overall_pressure(booking_metrics)

        # Derive crowd level indicator
        crowd_level = self._derive_crowd_level(overall_pressure)

        # Generate insights and recommendations
        insights = self._generate_insights(booking_metrics, overall_pressure)
        recommendations = self._generate_recommendations(booking_metrics, crowd_level)

        return TravelBookingData(
            location_id=request.location_id,
            location_name=self._get_location_name(request.location_id),
            check_date=target_date,
            booking_metrics=booking_metrics,
            overall_booking_pressure=overall_pressure,
            crowd_level_indicator=crowd_level,
            insights=insights,
            recommendations=recommendations,
            data_freshness=datetime.now(),
        )

    async def _get_booking_metric(
        self,
        location_id: str,
        booking_type: BookingType,
        target_date: date,
        include_trends: bool = True,
        include_price_analysis: bool = True,
    ) -> BookingMetric:
        """Get booking metric for a specific type."""

        # Mock data generation (replace with actual API calls)
        base_capacity = self._get_base_capacity(location_id, booking_type)

        # Simulate booking patterns based on day of week and season
        booking_factor = self._calculate_booking_factor(target_date, booking_type)

        total_bookings = int(base_capacity * booking_factor)
        capacity_percentage = min(booking_factor * 100, 100)
        availability_score = max(0, 1 - booking_factor)

        # Price analysis
        price_increase = 0.0
        if include_price_analysis:
            price_increase = max(0, (booking_factor - 0.5) * 100)  # Price increase when >50% booked

        # Trend analysis
        trend = "stable"
        if include_trends:
            trend = self._analyze_booking_trend(location_id, booking_type, target_date)

        # Select primary data source
        primary_source = self.data_sources[booking_type][0]

        return BookingMetric(
            booking_type=booking_type,
            total_bookings=total_bookings,
            capacity_percentage=capacity_percentage,
            availability_score=availability_score,
            average_price_increase=price_increase,
            booking_trend=trend,
            data_source=primary_source,
            last_updated=datetime.now(),
        )

    def _get_base_capacity(self, location_id: str, booking_type: BookingType) -> int:
        """Get base capacity for a location and booking type."""
        # Mock capacity data (replace with actual data)
        capacity_map = {
            BookingType.HOTEL: 5000,
            BookingType.FLIGHT: 10000,
            BookingType.TRAIN: 8000,
            BookingType.CAB_RENTAL: 2000,
            BookingType.CAR_RENTAL: 1500,
            BookingType.ATTRACTION: 3000,
            BookingType.RESTAURANT: 4000,
        }

        # Adjust based on location popularity (mock)
        popularity_factor = random.uniform(0.5, 2.0)
        return int(capacity_map[booking_type] * popularity_factor)

    def _calculate_booking_factor(self, target_date: date, booking_type: BookingType) -> float:
        """Calculate booking factor based on date and type."""
        # Base booking rate
        base_rate = 0.6

        # Weekend effect
        if target_date.weekday() >= 5:  # Saturday, Sunday
            base_rate += 0.2

        # Seasonal effect (mock)
        month = target_date.month
        if month in [6, 7, 8, 12]:  # Summer and December
            base_rate += 0.15
        elif month in [1, 2, 11]:  # Low season
            base_rate -= 0.1

        # Booking type specific adjustments
        type_adjustments = {
            BookingType.HOTEL: 0.1,
            BookingType.FLIGHT: 0.05,
            BookingType.TRAIN: 0.0,
            BookingType.CAB_RENTAL: 0.2,
            BookingType.CAR_RENTAL: 0.1,
            BookingType.ATTRACTION: 0.15,
            BookingType.RESTAURANT: 0.25,
        }

        base_rate += type_adjustments.get(booking_type, 0)

        # Add some randomness
        base_rate += random.uniform(-0.1, 0.1)

        return max(0.1, min(0.95, base_rate))

    def _analyze_booking_trend(
        self, location_id: str, booking_type: BookingType, target_date: date
    ) -> str:
        """Analyze booking trend for the past week."""
        # Mock trend analysis (replace with actual historical data analysis)
        trends = ["increasing", "stable", "decreasing"]
        weights = [0.4, 0.4, 0.2]  # More likely to be increasing or stable
        return random.choices(trends, weights=weights)[0]

    def _calculate_overall_pressure(self, booking_metrics: List[BookingMetric]) -> float:
        """Calculate overall booking pressure score."""
        if not booking_metrics:
            return 0.0

        # Weighted average of capacity percentages and availability scores
        total_weight = 0
        weighted_pressure = 0

        # Weights for different booking types
        weights = {
            BookingType.HOTEL: 0.25,
            BookingType.FLIGHT: 0.20,
            BookingType.TRAIN: 0.15,
            BookingType.CAB_RENTAL: 0.10,
            BookingType.CAR_RENTAL: 0.10,
            BookingType.ATTRACTION: 0.15,
            BookingType.RESTAURANT: 0.05,
        }

        for metric in booking_metrics:
            weight = weights.get(metric.booking_type, 0.1)
            pressure = metric.capacity_percentage / 100.0
            weighted_pressure += pressure * weight
            total_weight += weight

        return weighted_pressure / total_weight if total_weight > 0 else 0.0

    def _derive_crowd_level(self, overall_pressure: float) -> str:
        """Derive crowd level from overall booking pressure."""
        if overall_pressure >= 0.85:
            return "extreme"
        elif overall_pressure >= 0.70:
            return "high"
        elif overall_pressure >= 0.50:
            return "moderate"
        else:
            return "low"

    def _generate_insights(
        self, booking_metrics: List[BookingMetric], overall_pressure: float
    ) -> List[str]:
        """Generate insights from booking data analysis."""
        insights = []

        # Overall pressure insight
        pressure_pct = int(overall_pressure * 100)
        insights.append(
            f"Overall booking pressure is at {pressure_pct}% across all travel services"
        )

        # High capacity bookings
        high_capacity = [m for m in booking_metrics if m.capacity_percentage > 80]
        if high_capacity:
            types = [m.booking_type.value.replace("_", " ") for m in high_capacity]
            insights.append(f"High demand detected for: {', '.join(types)}")

        # Price increases
        price_increases = [m for m in booking_metrics if m.average_price_increase > 20]
        if price_increases:
            types = [m.booking_type.value.replace("_", " ") for m in price_increases]
            insights.append(f"Significant price increases observed in: {', '.join(types)}")

        # Trending bookings
        increasing_trends = [m for m in booking_metrics if m.booking_trend == "increasing"]
        if increasing_trends:
            types = [m.booking_type.value.replace("_", " ") for m in increasing_trends]
            insights.append(f"Rising booking trends in: {', '.join(types)}")

        return insights

    def _generate_recommendations(
        self, booking_metrics: List[BookingMetric], crowd_level: str
    ) -> List[str]:
        """Generate recommendations based on booking patterns."""
        recommendations = []

        if crowd_level in ["high", "extreme"]:
            recommendations.append(
                "Consider booking accommodations and transportation well in advance"
            )
            recommendations.append(
                "Expect higher prices and limited availability across all services"
            )

            # Specific recommendations based on booking types
            low_availability = [m for m in booking_metrics if m.availability_score < 0.3]
            if low_availability:
                types = [m.booking_type.value.replace("_", " ") for m in low_availability]
                recommendations.append(f"Immediate booking recommended for: {', '.join(types)}")

        elif crowd_level == "moderate":
            recommendations.append("Book major services (hotels, flights) within the next few days")
            recommendations.append("Some price flexibility still available")

        else:  # low
            recommendations.append("Good availability across all travel services")
            recommendations.append("Potential for last-minute deals and competitive pricing")

        # Alternative timing suggestions
        if crowd_level in ["high", "extreme"]:
            recommendations.append("Consider visiting on weekdays for better availability")
            recommendations.append("Check alternative dates within ±3 days for better options")

        return recommendations

    def _get_location_name(self, location_id: str) -> str:
        """Get display name for location."""
        # Mock location name mapping (replace with actual location service)
        return location_id.replace("_", " ").title()


# Global service instance
travel_booking_service = TravelBookingService()
