"""
Travel Booking API Endpoints
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.indicators import BookingDataRequest, BookingType, TravelBookingData
from app.services.travel_booking_service import travel_booking_service

router = APIRouter()


@router.get("/{location_id}", response_model=TravelBookingData)
async def get_travel_booking_data(
    location_id: str,
    check_date: Optional[date] = Query(None, description="Target date for booking analysis"),
    booking_types: Optional[List[BookingType]] = Query(
        None, description="Specific booking types to include"
    ),
    include_trends: bool = Query(True, description="Include trend analysis"),
    include_price_analysis: bool = Query(True, description="Include price impact analysis"),
):
    """
    Get comprehensive travel booking data for a location.

    This endpoint provides booking pressure analysis across multiple travel services
    including hotels, flights, transportation, and attractions.
    """
    try:
        request = BookingDataRequest(
            location_id=location_id,
            target_date=check_date,
            booking_types=booking_types,
            include_trends=include_trends,
            include_price_analysis=include_price_analysis,
        )

        booking_data = await travel_booking_service.get_booking_data(request)
        return booking_data

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching booking data: {str(e)}")


@router.get("/{location_id}/summary")
async def get_booking_summary(location_id: str):
    """
    Get a quick summary of booking pressure for a location.
    """
    try:
        request = BookingDataRequest(
            location_id=location_id, include_trends=False, include_price_analysis=False
        )

        booking_data = await travel_booking_service.get_booking_data(request)

        return {
            "location_id": booking_data.location_id,
            "location_name": booking_data.location_name,
            "overall_pressure": booking_data.overall_booking_pressure,
            "crowd_level": booking_data.crowd_level_indicator,
            "high_demand_services": [
                m.booking_type.value
                for m in booking_data.booking_metrics
                if m.capacity_percentage > 80
            ],
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching booking summary: {str(e)}")
