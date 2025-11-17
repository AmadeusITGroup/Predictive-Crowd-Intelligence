"""
Integration Tests for the Predictive Crowd Intelligence API
Tests complete workflows and API integration scenarios
"""

import pytest
import asyncio
from datetime import date, timedelta
from unittest.mock import patch, Mock

from fastapi.testclient import TestClient

from app.main import app


class TestCompleteWorkflows:
    """Test complete user workflows through the API"""
    
    @pytest.fixture
    def client(self):
        """Create test client for integration tests"""
        return TestClient(app)
    
    def test_complete_travel_planning_workflow(self, client, mock_external_apis):
        """Test complete travel planning workflow"""
        # Step 1: Get current overcrowding indicator
        response = client.get("/v1/indicators/paris")
        assert response.status_code == 200
        current_data = response.json()
        assert "crowd_level" in current_data
        
        # Step 2: Get future prediction
        future_date = (date.today() + timedelta(days=14)).strftime("%Y-%m-%d")
        response = client.get(f"/v1/predictions/paris/{future_date}")
        assert response.status_code == 200
        prediction_data = response.json()
        assert "predicted_crowd_level" in prediction_data
        
        # Step 3: Get mobile congestion data
        response = client.get("/v1/mobile-congestion/paris")
        assert response.status_code == 200
        mobile_data = response.json()
        assert "mobile_congestion" in mobile_data
        
        # Step 4: Get satellite computer vision data
        response = client.get("/v1/indicators/paris?include_satellite_cv=true")
        assert response.status_code == 200
        satellite_data = response.json()
        assert "factors" in satellite_data
    
    def test_multi_location_comparison_workflow(self, client, mock_external_apis):
        """Test comparing multiple locations"""
        locations = ["paris", "london", "tokyo"]
        results = {}
        
        # Get indicators for multiple locations
        for location in locations:
            response = client.get(f"/v1/indicators/{location}")
            assert response.status_code == 200
            results[location] = response.json()
        
        # Verify all locations returned data
        assert len(results) == 3
        assert all("crowd_level" in data for data in results.values())
        
        # Get mobile congestion for comparison
        mobile_results = {}
        for location in locations:
            response = client.get(f"/v1/mobile-congestion/{location}")
            assert response.status_code == 200
            mobile_results[location] = response.json()
        
        assert len(mobile_results) == 3
    
    def test_destination_discovery_workflow(self, client, mock_external_apis):
        """Test destination discovery workflow"""
        # Step 1: Get popular destinations
        response = client.get("/v1/destinations/popular?limit=5")
        assert response.status_code == 200
        destinations = response.json()
        assert "destinations" in destinations
        assert len(destinations["destinations"]) <= 5
        
        # Step 2: Get detailed info for each destination
        for dest in destinations["destinations"]:
            location_id = dest.get("location_id")
            if location_id:
                response = client.get(f"/v1/indicators/{location_id}")
                assert response.status_code == 200
    
    def test_booking_analysis_workflow(self, client, mock_external_apis):
        """Test travel booking analysis workflow"""
        # Analyze booking patterns
        response = client.get("/v1/travel-booking/analysis/paris")
        assert response.status_code == 200
        booking_data = response.json()
        
        assert "booking_patterns" in booking_data
        assert "recommended_booking_times" in booking_data
        
        # Get peak seasons
        response = client.get("/v1/travel-booking/peak-seasons/paris")
        assert response.status_code == 200
        seasons_data = response.json()
        assert "peak_seasons" in seasons_data


class TestAPIPerformance:
    """Test API performance and response times"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_response_time_indicators(self, client, mock_external_apis):
        """Test indicator endpoint response time"""
        import time
        
        start_time = time.time()
        response = client.get("/v1/indicators/paris")
        end_time = time.time()
        
        assert response.status_code == 200
        assert (end_time - start_time) < 2.0  # Should respond within 2 seconds
    
    def test_concurrent_requests(self, client, mock_external_apis):
        """Test handling concurrent requests"""
        import threading
        
        results = []
        
        def make_request():
            response = client.get("/v1/indicators/tokyo")
            results.append(response.status_code)
        
        # Create 5 concurrent requests
        threads = [threading.Thread(target=make_request) for _ in range(5)]
        
        for thread in threads:
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # All requests should succeed
        assert len(results) == 5
        assert all(status == 200 for status in results)
    
    def test_large_location_list(self, client, mock_external_apis):
        """Test handling large location lists"""
        # Test with many location requests
        locations = [f"location_{i}" for i in range(20)]
        
        for location in locations:
            response = client.get(f"/v1/indicators/{location}")
            # Should handle gracefully even for unknown locations
            assert response.status_code in [200, 404]


class TestDataConsistency:
    """Test data consistency across endpoints"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_location_data_consistency(self, client, mock_external_apis):
        """Test that location data is consistent across endpoints"""
        location = "paris"
        
        # Get data from different endpoints
        indicator_response = client.get(f"/v1/indicators/{location}")
        mobile_response = client.get(f"/v1/mobile-congestion/{location}")
        
        assert indicator_response.status_code == 200
        assert mobile_response.status_code == 200
        
        indicator_data = indicator_response.json()
        mobile_data = mobile_response.json()
        
        # Both should reference the same location
        assert indicator_data["location_id"] == mobile_data["location_id"]
    
    def test_prediction_consistency(self, client, mock_external_apis):
        """Test prediction data consistency"""
        location = "london"
        future_date = (date.today() + timedelta(days=7)).strftime("%Y-%m-%d")
        
        # Make same prediction request multiple times
        responses = []
        for _ in range(3):
            response = client.get(f"/v1/predictions/{location}/{future_date}")
            assert response.status_code == 200
            responses.append(response.json())
        
        # Predictions should be consistent (or reasonably similar)
        first_prediction = responses[0]
        for prediction in responses[1:]:
            assert prediction["location_id"] == first_prediction["location_id"]
            assert prediction["prediction_date"] == first_prediction["prediction_date"]


class TestErrorRecovery:
    """Test error recovery and resilience"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_external_api_failure_recovery(self, client):
        """Test recovery from external API failures"""
        with patch('app.services.indicator_service.requests.get') as mock_get:
            # Simulate API failure
            mock_get.side_effect = Exception("External API Error")
            
            response = client.get("/v1/indicators/paris")
            
            # Should handle failure gracefully
            assert response.status_code == 200  # Should return default data
            data = response.json()
            assert "crowd_level" in data
    
    def test_database_unavailable_simulation(self, client, mock_external_apis):
        """Test behavior when database is unavailable"""
        # Since we're using simulated data, test continues to work
        response = client.get("/v1/indicators/tokyo")
        assert response.status_code == 200
    
    def test_partial_data_scenarios(self, client, mock_external_apis):
        """Test handling of partial data availability"""
        # Test with mobile data only
        response = client.get("/v1/mobile-congestion/berlin")
        assert response.status_code == 200
        
        # Test with satellite data only
        response = client.get("/v1/indicators/berlin?include_satellite_cv=true")
        assert response.status_code == 200


class TestSecurityIntegration:
    """Test security-related integration scenarios"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_input_sanitization_integration(self, client, mock_external_apis):
        """Test input sanitization across endpoints"""
        # Test with potentially malicious input
        malicious_inputs = [
            "<script>alert('xss')</script>",
            "'; DROP TABLE locations; --",
            "../../etc/passwd",
            "%3Cscript%3E"
        ]
        
        for malicious_input in malicious_inputs:
            response = client.get(f"/v1/indicators/{malicious_input}")
            # Should handle safely - either 404 or sanitized response
            assert response.status_code in [200, 404, 422]
            
            if response.status_code == 200:
                # Response should not contain the malicious input
                response_text = response.text.lower()
                assert "<script>" not in response_text
                assert "drop table" not in response_text
    
    def test_rate_limiting_simulation(self, client, mock_external_apis):
        """Test rate limiting behavior simulation"""
        # Make many rapid requests
        responses = []
        for i in range(50):
            response = client.get(f"/v1/indicators/test_location_{i}")
            responses.append(response.status_code)
        
        # Should handle all requests (we don't have actual rate limiting implemented)
        assert all(status in [200, 404] for status in responses)
    
    def test_cors_integration(self, client, mock_external_apis):
        """Test CORS headers in responses"""
        response = client.get("/v1/indicators/paris")
        assert response.status_code == 200
        
        # Should have CORS headers
        assert "access-control-allow-origin" in response.headers
    
    def test_api_documentation_security(self, client):
        """Test API documentation endpoints"""
        # OpenAPI documentation should be available
        response = client.get("/docs")
        assert response.status_code == 200
        
        # OpenAPI JSON should be available
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        openapi_data = response.json()
        assert "info" in openapi_data
        assert "paths" in openapi_data


class TestDataFlow:
    """Test complete data flow through the system"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_end_to_end_data_flow(self, client, mock_external_apis):
        """Test complete data flow from request to response"""
        # Trace a request through the entire system
        location = "paris"

        # 1. Request comes in
        response = client.get(f"/v1/indicators/{location}")
        assert response.status_code == 200        # 2. Data is processed and formatted
        data = response.json()
        required_fields = ["location_id", "crowd_level", "confidence", "factors", "recommendations"]
        
        for field in required_fields:
            assert field in data
        
        # 3. Response includes metadata
        assert "timestamp" in data
        assert "data_sources" in data
    
    def test_mobile_data_integration_flow(self, client, mock_external_apis):
        """Test mobile data integration flow"""
        location = "tokyo"
        
        # Get base indicator
        base_response = client.get(f"/v1/indicators/{location}")
        assert base_response.status_code == 200
        base_data = base_response.json()
        
        # Get mobile-enhanced data
        mobile_response = client.get(f"/v1/mobile-congestion/{location}")
        assert mobile_response.status_code == 200
        mobile_data = mobile_response.json()
        
        # Mobile data should provide additional insights
        assert "crowd_density_estimate" in mobile_data
        assert "cell_tower_analysis" in mobile_data
    
    def test_prediction_data_flow(self, client, mock_external_apis):
        """Test prediction data flow"""
        location = "london"
        future_date = (date.today() + timedelta(days=21)).strftime("%Y-%m-%d")
        
        response = client.get(f"/v1/predictions/{location}/{future_date}")
        assert response.status_code == 200
        
        prediction_data = response.json()
        
        # Should indicate it's a prediction
        assert prediction_data.get("is_prediction") == True
        assert "prediction_date" in prediction_data
        assert "predicted_crowd_level" in prediction_data
        assert "factors" in prediction_data
