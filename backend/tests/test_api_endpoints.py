"""
API Endpoint Tests for Predictive Crowd Intelligence
Tests all REST API endpoints for functionality and error handling
"""

import pytest
from fastapi.testclient import TestClient
from datetime import date, timedelta


class TestHealthEndpoints:
    """Test health and basic endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns welcome message"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Predictive Crowd Intelligence API" in data["message"]
    
    def test_health_check(self, client):
        """Test API documentation endpoint availability"""
        response = client.get("/docs")
        assert response.status_code == 200


class TestIndicatorEndpoints:
    """Test overcrowding indicator endpoints"""
    
    def test_get_indicator_valid_location(self, client, mock_external_apis):
        """Test getting indicator for valid location"""
        response = client.get("/v1/indicators/paris")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "paris"
        assert "crowd_level" in data
        assert "confidence" in data
        assert "recommendations" in data
        assert isinstance(data["recommendations"], list)
    
    def test_get_indicator_with_satellite_cv(self, client, mock_external_apis):
        """Test indicator with satellite computer vision"""
        response = client.get("/v1/indicators/tokyo?include_satellite_cv=true")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "tokyo"
        assert "factors" in data
    
    def test_get_indicator_invalid_location(self, client):
        """Test getting indicator for invalid location"""
        response = client.get("/v1/indicators/invalid_location_123")
        assert response.status_code == 404  # Not found is appropriate for invalid locations
    
    def test_get_indicator_empty_location(self, client):
        """Test getting indicator with empty location"""
        response = client.get("/v1/indicators/")
        assert response.status_code == 404


class TestPredictionEndpoints:
    """Test future prediction endpoints"""
    
    def test_predict_future_valid(self, client, mock_external_apis):
        """Test future prediction with valid data"""
        future_date = (date.today() + timedelta(days=30)).strftime("%Y-%m-%d")
        
        payload = {
            "prediction_date": future_date,
            "travel_stage": "pre_travel",
            "include_events": True,
            "include_weather": True,
            "include_seasonality": True
        }
        
        response = client.post("/v1/indicators/predict/paris", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "paris"
        assert "predicted_crowd_level" in data
        assert "prediction_date" in data
        assert "confidence" in data
        assert "factors" in data
        assert "recommendations" in data
    
    def test_predict_past_date(self, client):
        """Test prediction with past date (should fail)"""
        past_date = (date.today() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        payload = {
            "prediction_date": past_date,
            "travel_stage": "pre_travel"
        }
        
        response = client.post("/v1/indicators/predict/london", json=payload)
        assert response.status_code == 400  # API returns 400 for bad requests
    
    def test_predict_invalid_travel_stage(self, client):
        """Test prediction with invalid travel stage"""
        future_date = (date.today() + timedelta(days=30)).strftime("%Y-%m-%d")
        
        payload = {
            "prediction_date": future_date,
            "travel_stage": "invalid_stage"
        }
        
        response = client.post("/v1/indicators/predict/paris", json=payload)
        assert response.status_code == 422
    
    def test_get_future_prediction(self, client, mock_external_apis):
        """Test GET endpoint for future predictions"""
        future_date = (date.today() + timedelta(days=15)).strftime("%Y-%m-%d")
        
        response = client.get(f"/v1/indicators/london?prediction_date={future_date}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "london"
        # Check for either current or predicted crowd level
        assert "crowd_level" in data or "predicted_crowd_level" in data


class TestMobileCongestionEndpoints:
    """Test mobile network congestion endpoints"""
    
    def test_get_mobile_congestion_basic(self, client, mock_external_apis):
        """Test basic mobile congestion endpoint"""
        response = client.get("/v1/api/mobile-congestion/tokyo")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "tokyo"
        assert "mobile_congestion" in data
        assert "crowd_density_estimate" in data
        assert "data_quality" in data
    
    def test_get_mobile_congestion_with_params(self, client, mock_external_apis):
        """Test mobile congestion with query parameters"""
        response = client.get("/v1/api/mobile-congestion/paris?radius_km=5.0&include_historical=true")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "paris"
        assert "mobile_congestion" in data
    
    def test_get_crowd_estimate_mobile(self, client, mock_external_apis):
        """Test crowd estimate from mobile data"""
        response = client.get("/v1/api/mobile-congestion/london/crowd-estimate")
        assert response.status_code == 200
        
        data = response.json()
        # API returns nested structure
        assert "crowd_estimate" in data
        assert "crowd_level" in data["crowd_estimate"]
        assert "estimated_people_count" in data["crowd_estimate"]
        assert "confidence" in data["crowd_estimate"]
    
    def test_get_mobile_historical(self, client, mock_external_apis):
        """Test mobile congestion historical data"""
        response = client.get("/v1/api/mobile-congestion/paris/historical")
        assert response.status_code == 200
        
        data = response.json()
        assert "historical_patterns" in data
        assert "trends" in data  # API returns 'trends' not 'trend_analysis'
    
    def test_get_coverage_towers(self, client, mock_external_apis):
        """Test cell tower coverage endpoint"""
        response = client.get("/v1/api/mobile-congestion/coverage/towers?lat=48.8566&lon=2.3522")
        assert response.status_code == 200
        
        data = response.json()
        assert "cell_towers" in data  # API returns 'cell_towers' not 'towers'
        assert "coverage_analysis" in data or "coverage_area" in data


class TestDestinationEndpoints:
    """Test destination and city endpoints"""
    
    def test_get_popular_cities(self, client):
        """Test getting popular cities list"""
        response = client.get("/v1/destinations/popular")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert "Paris" in data
        assert "London" in data
        assert "Tokyo" in data


class TestTravelBookingEndpoints:
    """Test travel booking analysis endpoints"""
    
    def test_get_travel_booking_data(self, client, mock_external_apis):
        """Test travel booking data endpoint"""
        response = client.get("/v1/travel-booking/paris")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "paris"
        assert "overall_booking_pressure" in data  # API returns 'overall_booking_pressure'
        assert "insights" in data
    
    def test_get_booking_data_with_date(self, client, mock_external_apis):
        """Test booking data with specific date"""
        future_date = (date.today() + timedelta(days=60)).strftime("%Y-%m-%d")
        
        response = client.get(f"/v1/travel-booking/london?check_date={future_date}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["location_id"] == "london"


class TestErrorHandling:
    """Test error handling and edge cases"""
    
    def test_invalid_endpoint(self, client):
        """Test invalid endpoint returns 404"""
        response = client.get("/v1/invalid/endpoint")
        assert response.status_code == 404
    
    def test_malformed_json(self, client):
        """Test malformed JSON in POST requests"""
        response = client.post(
            "/v1/indicators/predict/paris",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
    
    def test_missing_required_fields(self, client):
        """Test POST with missing required fields"""
        response = client.post("/v1/indicators/predict/paris", json={})
        assert response.status_code == 422
    
    def test_cors_headers(self, client):
        """Test CORS headers are present"""
        response = client.get("/")
        assert "access-control-allow-origin" in response.headers