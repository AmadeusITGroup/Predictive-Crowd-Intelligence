import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

# Configure logging
logger = logging.getLogger(__name__)

from app.models.indicators import (
    OvercrowdingIndicatorResponse as BaseOvercrowdingIndicatorResponse,
)
from app.models.indicators import (
    OvercrowdingLevel,
    TravelStage,
)
from app.services.indicator_service import DataSource, OvercrowdingIndicatorService

router = APIRouter()


# Extend the base response model with additional fields specific to v2 API
class OvercrowdingIndicatorResponse(BaseOvercrowdingIndicatorResponse):
    """Extended response model for the v2 overcrowding indicator endpoint."""

    travel_stage: TravelStage = Field(..., description="The travel stage this indicator is for")
    indicator: Optional[OvercrowdingLevel] = Field(
        None, description="The calculated overcrowding level"
    )
    updated_at: datetime = Field(
        ..., alias="last_updated", description="When the data was last updated"
    )
    next_update: datetime = Field(
        default_factory=lambda: datetime.utcnow() + timedelta(hours=1),
        description="When the next update is expected",
    )
    sources: Dict[str, Any] = Field(
        default_factory=dict, description="Data sources used to calculate this indicator"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the indicator"
    )

    class Config:
        allow_population_by_field_name = True


class BatchIndicatorRequest(BaseModel):
    """Request model for batch indicator requests."""

    location_ids: List[str] = Field(
        ..., min_items=1, max_items=50, description="List of location IDs to get indicators for"
    )
    travel_stage: Optional[TravelStage] = Field(
        None, description="The travel stage to get indicators for"
    )
    date_range: Optional[tuple[datetime, datetime]] = Field(
        None, description="Date range to get indicators for (start, end)"
    )
    include_sources: bool = Field(
        False, description="Whether to include source data in the response"
    )


class BatchIndicatorResponse(BaseModel):
    """Response model for batch indicator requests."""

    indicators: List[OvercrowdingIndicatorResponse] = Field(
        ..., description="List of indicator responses"
    )
    requested_at: datetime = Field(..., description="When the request was processed")


@router.get("/test")
async def test_endpoint():
    """Test endpoint to verify the API is working."""
    import os
    import platform
    import sys
    import traceback

    # Simple response that doesn't depend on any external modules
    response = {
        "status": "success",
        "message": "Basic test endpoint is working!",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": {
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "platform": platform.platform(),
            "current_working_directory": os.getcwd(),
            "python_path": os.environ.get("PYTHONPATH", "Not set"),
        },
    }

    # Try to import required modules
    modules_to_check = ["fastapi", "pydantic", "uvicorn", "httpx"]
    modules_status = {}

    for module_name in modules_to_check:
        try:
            module = __import__(module_name)
            modules_status[module_name] = {
                "version": getattr(module, "__version__", "unknown"),
                "status": "ok",
                "path": (
                    os.path.dirname(module.__file__) if hasattr(module, "__file__") else "built-in"
                ),
            }
        except Exception as e:
            modules_status[module_name] = {
                "status": "error",
                "error": str(e),
                "traceback": traceback.format_exc(),
            }

    # Add module status to response
    response["modules"] = modules_status

    # Add environment variables (filtered)
    response["environment"]["environment_variables"] = {
        k: v
        for k, v in os.environ.items()
        if any(prefix in k for prefix in ("API_", "PYTHON", "UVICORN", "PATH"))
    }

    return response


@router.get("/{location_id}", response_model=OvercrowdingIndicatorResponse)
async def get_indicator(
    location_id: str,
    travel_stage: TravelStage = TravelStage.PRE_TRAVEL,
    date_range: Optional[str] = None,
    include_sources: bool = True,
):
    """
    Get the overcrowding indicator for a specific location.

    This endpoint provides real-time overcrowding information for a given location
    and travel stage, helping travelers make informed decisions.

    - **location_id**: Name of the location (e.g., 'Paris', 'London')
    - **travel_stage**: Stage of travel (pre_travel, in_travel, post_travel)
    - **date_range**: Optional date range for historical data (format: 'start_date,end_date')
    - **include_sources**: Whether to include data source details in the response
    """
    indicator_service = OvercrowdingIndicatorService()
    try:
        # Call the service with location_id parameter
        indicator_response = await indicator_service.get_indicator(
            location_id=location_id, travel_stage=travel_stage
        )
        return indicator_response
    except ValueError as e:
        logger.warning(f"Value error for location '{location_id}': {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.exception(
            f"An unexpected error occurred while fetching the indicator for '{location_id}'."
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.post("/batch", response_model=BatchIndicatorResponse)
async def get_indicators_batch(request: BatchIndicatorRequest):
    """
    Get overcrowding indicators for multiple locations in a single request.

    This is more efficient than making individual requests for each location.
    """
    service = OvercrowdingIndicatorService()
    indicators = []

    for location_id in request.location_ids:
        try:
            indicator_data = await service.get_indicator(
                location_id=location_id,
                travel_stage=request.travel_stage or TravelStage.PRE_TRAVEL,
                date_range=request.date_range,
                include_sources=request.include_sources,
            )

            if indicator_data:
                # Add next update time (current time + cache TTL / 2)
                next_update = datetime.utcnow() + timedelta(minutes=30)  # Default 30 minutes

                indicators.append(
                    {
                        **indicator_data,
                        "updated_at": datetime.utcnow().isoformat(),
                        "next_update": next_update.isoformat(),
                        "metadata": {
                            "cache_ttl_minutes": 60,
                            "data_sources_used": [source.value for source in DataSource],
                        },
                    }
                )

        except Exception as e:
            # Skip failed locations but log the error
            print(f"Error processing location {location_id}: {str(e)}")

    return {"indicators": indicators, "requested_at": datetime.utcnow()}


@router.get("/sources", response_model=List[dict])
async def list_data_sources():
    """
    List all available data sources and their status.
    """
    service = OvercrowdingIndicatorService()

    sources = []
    for source in DataSource:
        sources.append(
            {
                "id": source.value,
                "name": source.name.replace("_", " ").title(),
                "weight": service.data_source_weights.get(source, 0.0),
                "status": "active",  # In a real implementation, this would check if the source is available
            }
        )

    return sources
