from datetime import date, datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.indicators import (
    FuturePredictionRequest,
    FuturePredictionResponse,
    IndicatorRequest,
    OvercrowdingIndicatorResponse,
    TravelStage,
)
from app.services.indicator_service import OvercrowdingIndicatorService

router = APIRouter()
indicator_service = OvercrowdingIndicatorService()


@router.get("/{location_id}", response_model=OvercrowdingIndicatorResponse)
async def get_overcrowding_indicator(
    location_id: str,
    travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
    date_range: Optional[str] = None,
    include_satellite_cv: bool = Query(
        False, description="Include satellite computer vision analysis"
    ),
):
    """
    Get the current overcrowding indicator for a specific location.

    - **location_id**: Unique identifier for the location (city code, IATA code, etc.)
    - **travel_stage**: Stage of travel (pre-travel, in-travel, post-travel)
    - **date_range**: Optional date range for the indicator (format: 'start_date,end_date' in ISO format)
    """
    try:
        # Parse date range if provided
        date_range_tuple = None
        if date_range:
            try:
                start_str, end_str = date_range.split(",")
                start_date = datetime.fromisoformat(start_str.strip())
                end_date = datetime.fromisoformat(end_str.strip())
                date_range_tuple = (start_date, end_date)
            except (ValueError, AttributeError):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid date range format. Use 'start_date,end_date' in ISO format.",
                )

        # Get indicator from service
        indicator = await indicator_service.get_indicator(
            location_id=location_id,
            travel_stage=travel_stage,
            include_satellite_cv=include_satellite_cv,
            date_range=date_range_tuple,
        )

        return indicator

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/batch", response_model=List[OvercrowdingIndicatorResponse])
async def get_batch_indicators(requests: List[IndicatorRequest]):
    """
    Get overcrowding indicators for multiple locations in a single request.
    """
    try:
        results = []
        for request in requests:
            try:
                indicator = await indicator_service.get_indicator(
                    location_id=request.location_id,
                    travel_stage=request.travel_stage,
                    date_range=request.date_range,
                )
                results.append(indicator)
            except Exception as e:
                # Log the error but continue with other requests
                continue

        if not results:
            raise HTTPException(
                status_code=404,
                detail="No indicators could be generated for the provided locations",
            )

        return results

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/predict/{location_id}", response_model=FuturePredictionResponse)
async def predict_future_overcrowding(location_id: str, request: FuturePredictionRequest):
    """
    Get future overcrowding prediction for a specific location and date.

    - **location_id**: Unique identifier for the location
    - **request**: Prediction request with date and options
    """
    try:
        # Validate prediction date is in the future
        if request.prediction_date <= date.today():
            raise HTTPException(status_code=400, detail="Prediction date must be in the future")

        # Get future prediction
        prediction = await indicator_service.get_future_prediction(
            location_id=location_id,
            prediction_date=request.prediction_date,
            travel_stage=request.travel_stage,
            include_events=request.include_events,
            include_weather=request.include_weather,
            include_seasonality=request.include_seasonality,
            include_satellite_cv=request.include_satellite_cv,
        )

        return prediction

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{location_id}/with-prediction", response_model=OvercrowdingIndicatorResponse)
async def get_indicator_with_prediction(
    location_id: str,
    prediction_date: Optional[date] = Query(
        None, description="Future date for prediction (YYYY-MM-DD)"
    ),
    travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
):
    """
    Get current indicator or future prediction based on the date provided.

    If prediction_date is provided and is in the future, returns prediction data.
    Otherwise returns current indicator data.

    - **location_id**: Unique identifier for the location
    - **prediction_date**: Optional future date for prediction
    - **travel_stage**: Stage of travel
    """
    try:
        indicator = await indicator_service.get_indicator_with_prediction(
            location_id=location_id, prediction_date=prediction_date, travel_stage=travel_stage
        )

        return indicator

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")
