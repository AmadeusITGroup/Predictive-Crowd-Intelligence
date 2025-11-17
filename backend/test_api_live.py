#!/usr/bin/env python3
"""
Simple script to test API endpoints
"""
import requests
import json
import sys

def test_endpoint(url, method="GET", data=None):
    """Test a single endpoint"""
    try:
        if method == "GET":
            response = requests.get(url, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=10)
        
        print(f"✅ {method} {url}")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        print()
        return True
    except Exception as e:
        print(f"❌ {method} {url}")
        print(f"   Error: {str(e)}")
        print()
        return False

def main():
    base_url = "http://localhost:8000"
    
    # Test endpoints
    endpoints = [
        # Basic endpoints
        ("GET", "/"),
        ("GET", "/docs"),
        
        # Indicator endpoints
        ("GET", "/v1/indicators/paris"),
        ("GET", "/v1/indicators/tokyo?include_satellite_cv=true"),
        
        # Destination endpoints
        ("GET", "/v1/destinations/popular"),
        
        # Mobile congestion endpoints
        ("GET", "/v1/api/mobile-congestion/tokyo"),
        ("GET", "/v1/api/mobile-congestion/paris?radius_km=5.0"),
        
        # Travel booking endpoints
        ("GET", "/v1/travel-booking/paris"),
    ]
    
    print("🧪 Testing API Endpoints")
    print("=" * 50)
    
    total_tests = len(endpoints)
    passed_tests = 0
    
    for method, endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        if test_endpoint(url, method):
            passed_tests += 1
    
    print("=" * 50)
    print(f"Results: {passed_tests}/{total_tests} endpoints working")
    
    if passed_tests == total_tests:
        print("🎉 All API endpoints are working!")
        return 0
    else:
        print("⚠️  Some endpoints have issues")
        return 1

if __name__ == "__main__":
    sys.exit(main())