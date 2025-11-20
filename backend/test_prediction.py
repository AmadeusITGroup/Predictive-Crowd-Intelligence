#!/usr/bin/env python3
"""
Quick test script for the new future prediction API
"""
import requests
import json
from datetime import date, timedelta

# Test data
base_url = "http://localhost:8000"
test_location = "paris"
future_date = (date.today() + timedelta(days=30)).strftime("%Y-%m-%d")

def test_prediction_endpoint():
    """Test the POST prediction endpoint"""
    url = f"{base_url}/v1/indicators/predict/{test_location}"
    
    payload = {
        "prediction_date": future_date,
        "travel_stage": "pre_travel",
        "include_events": True,
        "include_weather": True,
        "include_seasonality": True
    }
    
    print(f"Testing prediction for {test_location} on {future_date}")
    print(f"URL: {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Prediction API working!")
            print(f"Predicted crowd level: {data.get('predicted_crowd_level')}")
            print(f"Confidence: {data.get('confidence')}")
            print(f"Alternative dates: {len(data.get('alternative_dates', []))}")
        else:
            print("❌ API Error:")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Is it running on port 8000?")
    except Exception as e:
        print(f"❌ Error: {e}")

def test_unified_endpoint():
    """Test the GET endpoint with prediction date"""
    url = f"{base_url}/v1/indicators/{test_location}/with-prediction"
    
    params = {
        "prediction_date": future_date,
        "travel_stage": "pre_travel"
    }
    
    print(f"\nTesting unified endpoint for {test_location} on {future_date}")
    print(f"URL: {url}")
    print(f"Params: {params}")
    
    try:
        response = requests.get(url, params=params)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Unified API working!")
            print(f"Is prediction: {data.get('is_prediction')}")
            print(f"Crowd level: {data.get('crowd_level')}")
            print(f"Prediction date: {data.get('prediction_date')}")
        else:
            print("❌ API Error:")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Is it running on port 8000?")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🚀 Testing Future Prediction API")
    print("=" * 50)
    
    test_prediction_endpoint()
    test_unified_endpoint()
    
    print("\n✨ Test complete!")
