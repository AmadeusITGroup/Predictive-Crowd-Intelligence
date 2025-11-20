"""
Unit Tests for Data Models
Tests data validation, serialization, and model functionality
"""

import pytest
from datetime import date, datetime, timedelta
from pydantic import ValidationError

from app.models.indicators import (
    OvercrowdingLevel, TravelStage, OvercrowdingIndicator,
    IndicatorRequest, FuturePredictionRequest, FuturePredictionResponse,
    Destination, DestinationType, OvercrowdingIndicatorResponse,
    BookingType, BookingMetric, TravelBookingData, BookingDataRequest
)


class TestOvercrowdingIndicatorModel:
    """Test the OvercrowdingIndicator data model"""
    
    def test_indicator_creation(self):
        """Test creating an overcrowding indicator"""
        indicator = OvercrowdingIndicator(
            location_id="paris_001",
            location_name="Paris",
            current_crowd_level=0.75,
            overcrowding_level=OvercrowdingLevel.HIGH,
            last_updated=datetime.now(),
            data_sources=["osm", "weather", "events"],
            recommendations=["Visit early morning", "Use public transport"],
            confidence_score=0.85
        )
        
        assert indicator.location_id == "paris_001"
        assert indicator.location_name == "Paris"
        assert indicator.overcrowding_level == OvercrowdingLevel.HIGH
        assert indicator.confidence_score == 0.85
        assert len(indicator.recommendations) == 2
    
    def test_indicator_validation(self):
        """Test indicator data validation"""
        # Test confidence bounds
        with pytest.raises(ValidationError):
            OvercrowdingIndicator(
                location_id="test",
                location_name="Test",
                current_crowd_level=0.5,
                overcrowding_level=OvercrowdingLevel.LOW,
                last_updated=datetime.now(),
                data_sources=["test"],
                confidence_score=1.5  # Invalid: > 1.0
            )
        
        with pytest.raises(ValidationError):
            OvercrowdingIndicator(
                location_id="test",
                location_name="Test",
                current_crowd_level=0.5,
                overcrowding_level=OvercrowdingLevel.LOW,
                last_updated=datetime.now(),
                data_sources=["test"],
                confidence_score=-0.1  # Invalid: < 0.0
            )
    
    def test_crowd_level_enum(self):
        """Test OvercrowdingLevel enum functionality"""
        assert OvercrowdingLevel.LOW.value == "low"
        assert OvercrowdingLevel.MODERATE.value == "moderate"
        assert OvercrowdingLevel.HIGH.value == "high"
        assert OvercrowdingLevel.EXTREME.value == "extreme"


class TestIndicatorRequestModel:
    """Test IndicatorRequest model"""
    
    def test_request_creation(self):
        """Test creating indicator request"""
        request = IndicatorRequest(
            location_id="tokyo",
            travel_stage=TravelStage.PRE_TRAVEL,
            prediction_date=date.today() + timedelta(days=7)
        )
        
        assert request.location_id == "tokyo"
        assert request.travel_stage == TravelStage.PRE_TRAVEL
        assert request.prediction_date is not None
    
    def test_default_travel_stage(self):
        """Test default travel stage"""
        request = IndicatorRequest(location_id="london")
        assert request.travel_stage == TravelStage.PRE_TRAVEL


class TestFuturePredictionRequestModel:
    """Test FuturePredictionRequest model"""
    
    def test_prediction_request_creation(self):
        """Test creating future prediction request"""
        future_date = date.today() + timedelta(days=30)
        request = FuturePredictionRequest(
            prediction_date=future_date,
            travel_stage=TravelStage.IN_TRAVEL,
            include_events=True,
            include_weather=True,
            include_seasonality=True,
            include_satellite_cv=False
        )
        
        assert request.prediction_date == future_date
        assert request.travel_stage == TravelStage.IN_TRAVEL
        assert request.include_events == True
        assert request.include_satellite_cv == False
    
    def test_prediction_defaults(self):
        """Test prediction request defaults"""
        future_date = date.today() + timedelta(days=7)
        request = FuturePredictionRequest(prediction_date=future_date)
        
        assert request.travel_stage == TravelStage.PRE_TRAVEL
        assert request.include_events == True
        assert request.include_weather == True
        assert request.include_seasonality == True
        assert request.include_satellite_cv == True


class TestDestinationModel:
    """Test Destination model"""
    
    def test_destination_creation(self):
        """Test creating destination"""
        destination = Destination(
            id="eiffel_tower",
            name="Eiffel Tower",
            type=DestinationType.LANDMARK,
            country_code="FR",
            coordinates=(48.8584, 2.2945),
            timezone="Europe/Paris",
            last_updated=datetime.now()
        )
        
        assert destination.id == "eiffel_tower"
        assert destination.name == "Eiffel Tower"
        assert destination.type == DestinationType.LANDMARK
        assert destination.country_code == "FR"
    
    def test_destination_type_enum(self):
        """Test DestinationType enum"""
        assert DestinationType.CITY.value == "city"
        assert DestinationType.AIRPORT.value == "airport"
        assert DestinationType.LANDMARK.value == "landmark"
        assert DestinationType.REGION.value == "region"


class TestBookingModels:
    """Test booking-related models"""
    
    def test_booking_type_enum(self):
        """Test BookingType enum"""
        assert BookingType.HOTEL.value == "hotel"
        assert BookingType.FLIGHT.value == "flight"
        assert BookingType.TRAIN.value == "train"
        assert BookingType.CAR_RENTAL.value == "car_rental"
    
    def test_booking_metric_creation(self):
        """Test creating booking metric"""
        metric = BookingMetric(
            booking_type=BookingType.HOTEL,
            total_bookings=1500,
            capacity_percentage=75.0,
            availability_score=0.25,
            average_price_increase=15.0,
            booking_trend="increasing",
            data_source="booking.com",
            last_updated=datetime.now()
        )
        
        assert metric.booking_type == BookingType.HOTEL
        assert metric.total_bookings == 1500
        assert metric.capacity_percentage == 75.0
        assert metric.availability_score == 0.25
    
    def test_travel_booking_data_creation(self):
        """Test creating travel booking data"""
        booking_data = TravelBookingData(
            location_id="paris",
            location_name="Paris",
            check_date=date.today(),
            booking_metrics=[],
            overall_booking_pressure=0.65,
            crowd_level_indicator="moderate",
            insights=["High hotel demand"],
            recommendations=["Book early"],
            data_freshness=datetime.now()
        )
        
        assert booking_data.location_id == "paris"
        assert booking_data.overall_booking_pressure == 0.65
        assert booking_data.crowd_level_indicator == "moderate"


class TestTravelStageEnum:
    """Test TravelStage enum"""
    
    def test_travel_stage_values(self):
        """Test travel stage enum values"""
        assert TravelStage.PRE_TRAVEL.value == "pre_travel"
        assert TravelStage.IN_TRAVEL.value == "in_travel"
        assert TravelStage.POST_TRAVEL.value == "post_travel"


class TestModelSerialization:
    """Test model serialization and deserialization"""
    
    def test_indicator_json_serialization(self):
        """Test indicator JSON serialization"""
        indicator = OvercrowdingIndicator(
            location_id="test_001",
            location_name="Test Location",
            current_crowd_level=0.8,
            overcrowding_level=OvercrowdingLevel.HIGH,
            last_updated=datetime.now(),
            data_sources=["test"],
            confidence_score=0.95,
            recommendations=["Visit early", "Use alternative transport"]
        )
        
        # Test model_dump (Pydantic v2 method)
        data = indicator.model_dump()
        
        assert data["location_id"] == "test_001"
        assert data["overcrowding_level"] == "high"
        assert data["confidence_score"] == 0.95
        assert len(data["recommendations"]) == 2
    
    def test_prediction_request_serialization(self):
        """Test prediction request serialization"""
        future_date = date.today() + timedelta(days=15)
        request = FuturePredictionRequest(
            prediction_date=future_date,
            travel_stage=TravelStage.PRE_TRAVEL,
            include_events=True
        )
        
        data = request.model_dump()
        
        assert data["travel_stage"] == "pre_travel"
        assert data["include_events"] == True
        assert "prediction_date" in data


class TestValidationEdgeCases:
    """Test edge cases and validation scenarios"""
    
    def test_future_date_validation(self):
        """Test future date requirements in prediction requests"""
        # This should work - future date
        future_date = date.today() + timedelta(days=1)
        request = FuturePredictionRequest(prediction_date=future_date)
        assert request.prediction_date == future_date
        
        # Past dates should be handled by the API layer, not model validation
        past_date = date.today() - timedelta(days=1)
        request_past = FuturePredictionRequest(prediction_date=past_date)
        assert request_past.prediction_date == past_date  # Model allows it, API validates
    
    def test_empty_lists_handling(self):
        """Test handling of empty lists in models"""
        indicator = OvercrowdingIndicator(
            location_id="test",
            location_name="Test",
            current_crowd_level=0.5,
            overcrowding_level=OvercrowdingLevel.MODERATE,
            last_updated=datetime.now(),
            data_sources=[],  # Empty list
            recommendations=[],  # Empty list
            confidence_score=0.5
        )
        
        assert indicator.data_sources == []
        assert indicator.recommendations == []