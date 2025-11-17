from datetime import date, datetime
from enum import Enum
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field


class TravelStage(str, Enum):
    PRE_TRAVEL = "pre_travel"
    IN_TRAVEL = "in_travel"
    POST_TRAVEL = "post_travel"


class OvercrowdingLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    EXTREME = "extreme"


class OvercrowdingIndicator(BaseModel):
    location_id: str
    location_name: str
    current_crowd_level: float = Field(
        ..., ge=0, le=1, description="Crowd level from 0 (empty) to 1 (maximum capacity)"
    )
    overcrowding_level: OvercrowdingLevel
    last_updated: datetime
    data_sources: List[str]
    recommendations: List[str] = []
    confidence_score: float = Field(
        ..., ge=0, le=1, description="Confidence in the indicator from 0 to 1"
    )


class IndicatorRequest(BaseModel):
    location_id: str
    travel_stage: TravelStage = TravelStage.PRE_TRAVEL
    date_range: Optional[Tuple[datetime, datetime]] = None
    prediction_date: Optional[date] = Field(None, description="Future date for crowd prediction")


class FuturePredictionRequest(BaseModel):
    """Request model for future crowd predictions."""

    prediction_date: date = Field(..., description="Date for prediction (future date)")
    travel_stage: TravelStage = Field(TravelStage.PRE_TRAVEL, description="Travel stage")
    include_events: bool = Field(True, description="Include event-based predictions")
    include_weather: bool = Field(True, description="Include weather-based predictions")
    include_seasonality: bool = Field(True, description="Include seasonal patterns")
    include_satellite_cv: bool = Field(
        True, description="Include satellite computer vision analysis"
    )


class DestinationType(str, Enum):
    CITY = "city"
    AIRPORT = "airport"
    LANDMARK = "landmark"
    REGION = "region"


class Destination(BaseModel):
    id: str
    name: str
    type: DestinationType
    country_code: str
    coordinates: Tuple[float, float]  # (latitude, longitude)
    population: Optional[int] = None
    tourist_capacity: Optional[int] = None
    timezone: str
    last_updated: datetime


class OvercrowdingIndicatorResponse(BaseModel):
    """Response model for overcrowding indicator data."""

    location_id: str = Field(..., description="Unique identifier for the location")
    location_name: str = Field(..., description="Display name of the location")
    latitude: float = Field(..., description="Latitude of the location")
    longitude: float = Field(..., description="Longitude of the location")
    crowd_level: str = Field(..., description="Current crowd level: 'low', 'medium', or 'high'")
    last_updated: datetime = Field(..., description="Timestamp when the data was last updated")
    confidence: float = Field(
        ..., ge=0, le=1, description="Confidence score of the indicator (0-1)"
    )
    data_sources: List[str] = Field(
        ..., description="List of data sources used for the calculation"
    )
    details: dict = Field(..., description="Detailed breakdown of the indicator data")
    factors: Optional[dict] = Field(
        None, description="Analysis factors including satellite CV data"
    )
    recommendations: List[str] = Field(
        ..., description="List of recommendations based on the current conditions"
    )
    alternative_dates: List[dict] = Field(
        default=[], description="Alternative dates with lower crowd levels"
    )
    travel_stage: Optional[TravelStage] = Field(
        TravelStage.PRE_TRAVEL, description="Travel stage for the request"
    )
    prediction_date: Optional[date] = Field(
        None, description="Date for which the prediction was made"
    )
    is_prediction: bool = Field(
        False, description="Whether this is a future prediction or current data"
    )


class FuturePredictionResponse(BaseModel):
    """Response model for future crowd predictions."""

    location_id: str = Field(..., description="Unique identifier for the location")
    location_name: str = Field(..., description="Display name of the location")
    latitude: float = Field(..., description="Latitude of the location")
    longitude: float = Field(..., description="Longitude of the location")
    prediction_date: date = Field(..., description="Date for which the prediction is made")
    predicted_crowd_level: str = Field(
        ..., description="Predicted crowd level: 'low', 'medium', or 'high'"
    )
    confidence: float = Field(
        ..., ge=0, le=1, description="Confidence score of the prediction (0-1)"
    )
    factors: dict = Field(..., description="Factors influencing the prediction")
    recommendations: List[str] = Field(..., description="Date-specific recommendations")
    alternative_dates: List[dict] = Field(
        ..., description="Alternative dates with lower crowd levels"
    )
    created_at: datetime = Field(..., description="Timestamp when the prediction was generated")
    travel_stage: TravelStage = Field(
        TravelStage.PRE_TRAVEL, description="Travel stage for the request"
    )


class DestinationSearch(BaseModel):
    """Model for destination search requests."""

    query: str = Field(..., description="Search query string")
    limit: int = Field(10, ge=1, le=50, description="Maximum number of results to return")
    country_code: Optional[str] = Field(
        None, description="Filter by country code (ISO 3166-1 alpha-2)"
    )
    destination_type: Optional[DestinationType] = Field(
        None, description="Filter by destination type"
    )
    min_population: Optional[int] = Field(None, ge=0, description="Minimum population filter")
    max_population: Optional[int] = Field(None, ge=1, description="Maximum population filter")


# Travel Booking Data Models
class BookingType(str, Enum):
    HOTEL = "hotel"
    FLIGHT = "flight"
    TRAIN = "train"
    CAB_RENTAL = "cab_rental"
    CAR_RENTAL = "car_rental"
    ATTRACTION = "attraction"
    RESTAURANT = "restaurant"


class BookingMetric(BaseModel):
    """Individual booking metric for a specific type."""

    booking_type: BookingType = Field(..., description="Type of booking")
    total_bookings: int = Field(..., ge=0, description="Total number of bookings")
    capacity_percentage: float = Field(
        ..., ge=0, le=100, description="Percentage of total capacity booked"
    )
    availability_score: float = Field(
        ..., ge=0, le=1, description="Availability score (1=high availability, 0=no availability)"
    )
    average_price_increase: float = Field(
        0.0, description="Percentage increase in average prices compared to baseline"
    )
    booking_trend: str = Field(..., description="Trend: 'increasing', 'stable', 'decreasing'")
    data_source: str = Field(..., description="Source of the booking data")
    last_updated: datetime = Field(..., description="When this metric was last updated")


class TravelBookingData(BaseModel):
    """Comprehensive travel booking data for a location."""

    location_id: str = Field(..., description="Location identifier")
    location_name: str = Field(..., description="Location display name")
    check_date: date = Field(..., description="Date for which booking data is retrieved")
    booking_metrics: List[BookingMetric] = Field(..., description="List of booking metrics by type")
    overall_booking_pressure: float = Field(
        ..., ge=0, le=1, description="Overall booking pressure score (0-1)"
    )
    crowd_level_indicator: str = Field(
        ..., description="Derived crowd level: 'low', 'moderate', 'high', 'extreme'"
    )
    insights: List[str] = Field(default=[], description="Key insights from booking data analysis")
    recommendations: List[str] = Field(
        default=[], description="Recommendations based on booking patterns"
    )
    data_freshness: datetime = Field(..., description="Timestamp when data was collected")


class BookingDataRequest(BaseModel):
    """Request model for travel booking data."""

    location_id: str = Field(..., description="Location to analyze")
    target_date: Optional[date] = Field(
        None, description="Target date for analysis (defaults to current date)"
    )
    booking_types: Optional[List[BookingType]] = Field(
        None, description="Specific booking types to include"
    )
    include_trends: bool = Field(True, description="Include trend analysis")
    include_price_analysis: bool = Field(True, description="Include price impact analysis")
