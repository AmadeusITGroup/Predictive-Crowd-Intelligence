# Test Configuration for Predictive Crowd Intelligence Backend

import os
import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

# Set test environment
os.environ["TESTING"] = "true"
os.environ["GOOGLE_MAPS_API_KEY"] = "test_key"
os.environ["AMADEUS_API_KEY"] = "test_key"
os.environ["AMADEUS_API_SECRET"] = "test_secret"

from app.main import app

@pytest.fixture
def client():
    """Test client for FastAPI app"""
    return TestClient(app)

@pytest.fixture
def mock_external_apis():
    """Mock external API calls for testing"""
    with patch('requests.get') as mock_get, \
         patch('requests.post') as mock_post:
        
        # Mock Google Maps response
        mock_get.return_value.json.return_value = {
            "results": [{"geometry": {"location": {"lat": 48.8566, "lng": 2.3522}}}],
            "status": "OK"
        }
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = "mocked response"
        
        # Mock POST responses
        mock_post.return_value.json.return_value = {"status": "success"}
        mock_post.return_value.status_code = 200
        
        yield mock_get, mock_post

@pytest.fixture
def sample_location_data():
    """Sample location data for testing"""
    return {
        "location_id": "paris",
        "location_name": "Paris, France",
        "latitude": 48.8566,
        "longitude": 2.3522,
        "crowd_level": "medium",
        "confidence": 0.85
    }

@pytest.fixture
def sample_mobile_data():
    """Sample mobile congestion data for testing"""
    return {
        "location_id": "paris",
        "mobile_congestion": {
            "overall_congestion_level": "moderate",
            "congestion_score": 0.65,
            "active_connections": 2150,
            "network_utilization": 78.3,
            "peak_usage_times": [
                {"time": "08:00-10:00", "description": "Morning commute"},
                {"time": "17:00-19:00", "description": "Evening rush"}
            ]
        },
        "crowd_density_estimate": {
            "crowd_level": "moderate",
            "density_score": 0.72,
            "estimated_people_count": 850,
            "confidence": 0.88,
            "methodology": "mobile_network_analysis"
        }
    }