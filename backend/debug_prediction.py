#!/usr/bin/env python3
"""
Debug script to test prediction service directly
"""
import asyncio
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from datetime import date, timedelta
from app.services.indicator_service import OvercrowdingIndicatorService

async def test_prediction_service():
    """Test the prediction service directly"""
    try:
        service = OvercrowdingIndicatorService()
        future_date = date.today() + timedelta(days=30)
        
        print(f"Testing prediction service for Paris on {future_date}")
        
        # Test the prediction method directly
        result = await service.get_future_prediction(
            location_id="paris",
            prediction_date=future_date,
            travel_stage="pre_travel",
            include_events=True,
            include_weather=True,
            include_seasonality=True
        )
        
        print("✅ Prediction service working!")
        print(f"Predicted crowd level: {result.predicted_crowd_level}")
        print(f"Confidence: {result.confidence}")
        
    except Exception as e:
        print(f"❌ Error in prediction service: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🔍 Testing prediction service directly")
    asyncio.run(test_prediction_service())
