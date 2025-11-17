"""
Unconventional Bug Tests - Tests for subtle issues identified in bug analysis.

These tests focus on edge cases, race conditions, and scenarios that
conventional testing might miss.
"""

import asyncio
import pytest
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from app.services.indicator_service import OvercrowdingIndicatorService
from app.models import TravelStage


class TestCacheRaceConditions:
    """Test cache-related race conditions and memory issues."""

    @pytest.mark.asyncio
    async def test_cache_race_condition(self):
        """Test that concurrent cache access doesn't cause KeyError."""
        service = OvercrowdingIndicatorService()
        
        # Populate cache with test data
        service._set_cached_data("test_key", {"data": "test"}, ttl_seconds=1)
        
        errors = []
        
        def access_cache():
            try:
                # Rapid access that might trigger race condition
                result = service._get_cached_data("test_key")
                return result
            except KeyError as e:
                errors.append(f"KeyError: {e}")
            except Exception as e:
                errors.append(f"Other error: {e}")
        
        # Create multiple threads accessing cache simultaneously
        with ThreadPoolExecutor(max_workers=10) as executor:
            # Wait for cache to expire during concurrent access
            time.sleep(1.1)
            
            futures = [executor.submit(access_cache) for _ in range(50)]
            results = [future.result() for future in futures]
        
        # Should not have any KeyErrors due to race conditions
        assert len(errors) == 0, f"Race condition errors detected: {errors}"

    def test_cache_memory_leak_simulation(self):
        """Test that cache grows unbounded with expired entries."""
        service = OvercrowdingIndicatorService()
        
        # Add many cache entries with short TTL
        for i in range(1000):
            service._set_cached_data(f"key_{i}", f"data_{i}", ttl_seconds=0.1)
        
        # Wait for all to expire
        time.sleep(0.2)
        
        # Cache should still contain expired entries (memory leak)
        assert len(service._cache) == 1000, "Cache should contain expired entries"
        assert len(service._cache_ttl) == 1000, "TTL dict should contain expired entries"
        
        # Accessing one should clean it up
        result = service._get_cached_data("key_0")
        assert result is None
        
        # But others remain (demonstrating the leak)
        assert len(service._cache) == 999, "Only accessed expired entry should be cleaned"


class TestCoordinateValidation:
    """Test coordinate validation edge cases."""

    @pytest.mark.asyncio
    async def test_invalid_coordinates_boundary(self):
        """Test behavior with coordinates outside valid ranges."""
        service = OvercrowdingIndicatorService()
        
        # Test coordinates outside valid ranges
        invalid_coords = [
            (91.0, 0.0),      # Latitude > 90
            (-91.0, 0.0),     # Latitude < -90
            (0.0, 181.0),     # Longitude > 180
            (0.0, -181.0),    # Longitude < -180
            (float('inf'), 0.0),  # Infinite latitude
            (0.0, float('nan')), # NaN longitude
        ]
        
        for lat, lon in invalid_coords:
            try:
                # This should ideally validate and reject invalid coordinates
                result = await service.get_indicator(
                    location_id="test",
                    lat=lat,
                    lon=lon
                )
                # If we get here, validation is missing
                print(f"WARNING: Invalid coordinates ({lat}, {lon}) were accepted")
            except Exception as e:
                # This is expected for invalid coordinates
                print(f"Correctly rejected invalid coordinates ({lat}, {lon}): {e}")

    @pytest.mark.asyncio 
    async def test_coordinate_precision_loss(self):
        """Test precision loss in coordinate handling."""
        service = OvercrowdingIndicatorService()
        
        # High precision coordinates
        precise_lat = 40.123456789012345
        precise_lon = -74.987654321098765
        
        with patch.object(service, '_get_location_coordinates') as mock_coords:
            mock_coords.return_value = (precise_lat, precise_lon)
            
            with patch.object(service, '_fetch_all_data') as mock_fetch:
                mock_fetch.return_value = {
                    "osm": {"population_density": "medium"},
                    "weather": {"status": "clear"},
                    "events": [],
                    "transit": {"alerts": []},
                    "mobile_congestion": {}
                }
                
                result = await service.get_indicator(location_id="test")
                
                # Check if precision is maintained
                returned_lat = result.latitude
                returned_lon = result.longitude
                
                lat_precision_loss = abs(precise_lat - returned_lat)
                lon_precision_loss = abs(precise_lon - returned_lon)
                
                print(f"Latitude precision loss: {lat_precision_loss}")
                print(f"Longitude precision loss: {lon_precision_loss}")
                
                # Flag if significant precision loss occurs
                if lat_precision_loss > 1e-10 or lon_precision_loss > 1e-10:
                    print("WARNING: Significant precision loss detected in coordinates")


class TestErrorHandlingSilentFailures:
    """Test error handling and silent failure scenarios."""

    @pytest.mark.asyncio
    async def test_all_data_sources_fail_silently(self):
        """Test behavior when all data sources fail but service appears successful."""
        service = OvercrowdingIndicatorService()
        
        # Mock all data fetching methods to fail
        with patch.object(service, '_fetch_osm_data', side_effect=Exception("OSM failed")):
            with patch.object(service, '_fetch_weather_data', side_effect=Exception("Weather failed")):
                with patch.object(service, '_fetch_events_data', side_effect=Exception("Events failed")):
                    with patch.object(service, '_fetch_transit_data', side_effect=Exception("Transit failed")):
                        with patch.object(service, '_fetch_mobile_congestion_data', side_effect=Exception("Mobile failed")):
                            with patch.object(service, '_get_location_coordinates') as mock_coords:
                                mock_coords.return_value = (40.7128, -74.0060)
                                
                                result = await service.get_indicator(location_id="test")
                                
                                # Service should indicate data source failures
                                # Currently, it silently continues with empty data
                                print(f"Result with all failures: {result}")
                                print(f"Confidence: {result.confidence}")
                                
                                # Check if user is informed about data source failures
                                details = result.details
                                if "data_source_failures" not in details:
                                    print("WARNING: No indication of data source failures to user")

    @pytest.mark.asyncio
    async def test_partial_data_source_failures(self):
        """Test behavior with partial data source failures."""
        service = OvercrowdingIndicatorService()
        
        # Mock some sources to fail, others to succeed
        with patch.object(service, '_fetch_osm_data', side_effect=Exception("OSM failed")):
            with patch.object(service, '_fetch_weather_data') as mock_weather:
                mock_weather.return_value = {"status": "clear", "temperature": {"temp": 25}}
                
                with patch.object(service, '_fetch_events_data', side_effect=Exception("Events failed")):
                    with patch.object(service, '_fetch_transit_data') as mock_transit:
                        mock_transit.return_value = {"stops_count": 5, "alerts": []}
                        
                        with patch.object(service, '_fetch_mobile_congestion_data', side_effect=Exception("Mobile failed")):
                            with patch.object(service, '_get_location_coordinates') as mock_coords:
                                mock_coords.return_value = (40.7128, -74.0060)
                                
                                result = await service.get_indicator(location_id="test")
                                
                                # Confidence should reflect partial data availability
                                print(f"Confidence with partial failures: {result.confidence}")
                                
                                # User should be informed about which sources failed
                                if result.confidence == 0.85:  # Default confidence
                                    print("WARNING: Confidence not adjusted for partial failures")


class TestAsyncResourceManagement:
    """Test async resource management and potential leaks."""

    @pytest.mark.asyncio
    async def test_concurrent_service_calls(self):
        """Test that concurrent service calls don't cause resource issues."""
        service = OvercrowdingIndicatorService()
        
        async def make_request(location_id):
            try:
                with patch.object(service, '_get_location_coordinates') as mock_coords:
                    mock_coords.return_value = (40.7128, -74.0060)
                    
                    with patch.object(service, '_fetch_all_data') as mock_fetch:
                        # Simulate network delay
                        await asyncio.sleep(0.1)
                        mock_fetch.return_value = {
                            "osm": {"population_density": "medium"},
                            "weather": {"status": "clear"},
                            "events": [],
                            "transit": {"alerts": []},
                            "mobile_congestion": {}
                        }
                        
                        return await service.get_indicator(location_id=location_id)
            except Exception as e:
                return f"Error: {e}"
        
        # Make many concurrent requests
        tasks = [make_request(f"location_{i}") for i in range(50)]
        
        start_time = time.time()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Check for errors or resource exhaustion
        errors = [r for r in results if isinstance(r, Exception) or (isinstance(r, str) and r.startswith("Error:"))]
        
        print(f"Completed {len(tasks)} concurrent requests in {end_time - start_time:.2f}s")
        print(f"Errors: {len(errors)}")
        
        if errors:
            print(f"Error details: {errors[:5]}")  # Show first 5 errors
        
        assert len(errors) < len(tasks) * 0.1, f"Too many errors in concurrent requests: {len(errors)}"


class TestTimezoneHandling:
    """Test timezone-related edge cases."""

    def test_timezone_consistency(self):
        """Test that timezone handling is consistent throughout the application."""
        service = OvercrowdingIndicatorService()
        
        # Mock datetime.utcnow to return different times
        fixed_utc_time = datetime(2024, 1, 15, 12, 0, 0)
        
        with patch('app.services.indicator_service.datetime') as mock_datetime:
            mock_datetime.utcnow.return_value = fixed_utc_time
            mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
            
            # Test cache TTL calculation
            service._set_cached_data("test_key", "test_data", ttl_seconds=3600)
            
            expected_expiry = fixed_utc_time + timedelta(seconds=3600)
            actual_expiry = service._cache_ttl["test_key"]
            
            assert actual_expiry == expected_expiry, f"TTL calculation timezone mismatch: {actual_expiry} vs {expected_expiry}"

    @pytest.mark.asyncio
    async def test_datetime_edge_cases(self):
        """Test edge cases in datetime handling."""
        service = OvercrowdingIndicatorService()
        
        # Test cache behavior around DST transitions, leap seconds, etc.
        edge_case_times = [
            datetime(2024, 3, 10, 2, 30, 0),  # DST transition in US
            datetime(2024, 12, 31, 23, 59, 59),  # Year end
            datetime(2024, 2, 29, 12, 0, 0),   # Leap year
        ]
        
        for test_time in edge_case_times:
            with patch('app.services.indicator_service.datetime') as mock_datetime:
                mock_datetime.utcnow.return_value = test_time
                mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
                
                # Test that cache operations work correctly
                service._set_cached_data("edge_case_key", "test_data", ttl_seconds=1)
                
                # Advance time by 2 seconds
                future_time = test_time + timedelta(seconds=2)
                mock_datetime.utcnow.return_value = future_time
                
                result = service._get_cached_data("edge_case_key")
                assert result is None, f"Cache should be expired at {test_time}"


if __name__ == "__main__":
    # Run specific unconventional tests
    pytest.main([__file__, "-v", "--tb=short"])
