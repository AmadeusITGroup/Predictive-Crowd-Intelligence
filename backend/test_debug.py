#!/usr/bin/env python3
"""
Simple test script to debug the indicator service method
"""
import asyncio
import sys
import os

# Add the parent directory to the path so we can import the app modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.indicator_service import OvercrowdingIndicatorService
from app.models.indicators import TravelStage

async def test_get_indicator():
    """Test the get_indicator method"""
    service = OvercrowdingIndicatorService()
    
    try:
        # Test without satellite CV first
        print("Testing without satellite CV...")
        result = await service.get_indicator(
            location_id="paris",
            travel_stage=TravelStage.PRE_TRAVEL,
            include_satellite_cv=False
        )
        print(f"Success without satellite CV: {result.location_id}")
        
        # Test with satellite CV
        print("Testing with satellite CV...")
        result_with_cv = await service.get_indicator(
            location_id="paris", 
            travel_stage=TravelStage.PRE_TRAVEL,
            include_satellite_cv=True
        )
        print(f"Success with satellite CV: {result_with_cv.location_id}")
        print(f"Factors included: {result_with_cv.factors is not None}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_get_indicator())
