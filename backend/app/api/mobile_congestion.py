"""
Mobile Congestion API endpoints for crowd detection.
"""

import logging

from fastapi import APIRouter, HTTPException, Query

from app.services.mobile_congestion_service import mobile_congestion_service
from app.services.osm_service import osm_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/mobile-congestion", tags=["Mobile Congestion"])


@router.get("/{location_id}")
async def get_mobile_congestion(
    location_id: str,
    radius_km: float = Query(
        default=2.0, ge=0.5, le=10.0, description="Search radius in kilometers"
    ),
    include_historical: bool = Query(
        default=False, description="Include historical pattern analysis"
    ),
):
    """
    Get mobile network congestion data for crowd detection.

    This endpoint analyzes mobile network congestion patterns to estimate
    crowd density and provide insights into real-time population distribution.

    Args:
        location_id: Location identifier (city name or coordinates)
        radius_km: Analysis radius in kilometers (0.5-10.0)
        include_historical: Whether to include historical pattern analysis

    Returns:
        Mobile congestion analysis including crowd density estimates
    """
    try:
        # Get location coordinates
        coordinates = await osm_service.get_location_coordinates(location_id)
        if not coordinates:
            raise HTTPException(status_code=404, detail=f"Location '{location_id}' not found")

        lat, lon = coordinates

        # Get mobile congestion data
        congestion_data = await mobile_congestion_service.get_mobile_congestion_data(
            location_id=location_id, lat=lat, lon=lon, radius_km=radius_km
        )

        # Add historical data if requested
        if include_historical:
            historical_data = await mobile_congestion_service.get_historical_congestion_pattern(
                location_id=location_id, days=7
            )
            congestion_data["historical_analysis"] = historical_data

        return congestion_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting mobile congestion for {location_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve mobile congestion data")


@router.get("/{location_id}/crowd-estimate")
async def get_crowd_estimate_from_mobile(
    location_id: str, radius_km: float = Query(default=2.0, ge=0.5, le=10.0)
):
    """
    Get crowd density estimate specifically from mobile data analysis.

    This endpoint focuses on the crowd estimation aspect of mobile congestion
    analysis, providing simplified metrics for integration with other systems.
    """
    try:
        coordinates = await osm_service.get_location_coordinates(location_id)
        if not coordinates:
            raise HTTPException(status_code=404, detail=f"Location '{location_id}' not found")

        lat, lon = coordinates

        # Get full congestion data
        congestion_data = await mobile_congestion_service.get_mobile_congestion_data(
            location_id=location_id, lat=lat, lon=lon, radius_km=radius_km
        )

        # Extract and enhance crowd estimate
        crowd_estimate = congestion_data.get("crowd_density_estimate", {})
        mobile_metrics = congestion_data.get("mobile_congestion", {})

        return {
            "location_id": location_id,
            "timestamp": congestion_data["timestamp"],
            "crowd_estimate": crowd_estimate,
            "supporting_metrics": {
                "congestion_level": mobile_metrics.get("congestion_level"),
                "network_utilization": mobile_metrics.get("network_utilization"),
                "active_connections": mobile_metrics.get("active_connections"),
                "data_confidence": congestion_data.get("data_quality", {}).get(
                    "confidence_score", 0.0
                ),
            },
            "methodology": "mobile_network_congestion_analysis",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting crowd estimate from mobile data for {location_id}: {e}")
        raise HTTPException(
            status_code=500, detail="Failed to retrieve crowd estimate from mobile data"
        )


@router.get("/{location_id}/historical")
async def get_historical_mobile_patterns(
    location_id: str,
    days: int = Query(default=7, ge=1, le=30, description="Number of days to analyze"),
):
    """
    Get historical mobile congestion patterns for trend analysis.

    This endpoint provides historical analysis of mobile network congestion
    patterns to identify trends and predict future crowd levels.
    """
    try:
        historical_data = await mobile_congestion_service.get_historical_congestion_pattern(
            location_id=location_id, days=days
        )

        return historical_data

    except Exception as e:
        logger.error(f"Error getting historical mobile patterns for {location_id}: {e}")
        raise HTTPException(
            status_code=500, detail="Failed to retrieve historical mobile congestion patterns"
        )


@router.get("/coverage/towers")
async def get_cell_tower_coverage(
    lat: float = Query(description="Latitude"),
    lon: float = Query(description="Longitude"),
    radius_km: float = Query(
        default=5.0, ge=1.0, le=20.0, description="Search radius in kilometers"
    ),
):
    """
    Get information about cell tower coverage in an area.

    This endpoint provides details about cellular network infrastructure
    that can be used for congestion analysis.
    """
    try:
        # Get nearby towers (this would typically query a real database)
        towers = await mobile_congestion_service._get_nearby_cell_towers(
            location_id=f"custom_{lat}_{lon}", lat=lat, lon=lon, radius_km=radius_km
        )

        return {
            "center_point": {"lat": lat, "lon": lon},
            "search_radius_km": radius_km,
            "towers_found": len(towers),
            "cell_towers": towers,
            "coverage_analysis": {
                "total_capacity": sum(tower.get("capacity", 0) for tower in towers),
                "average_capacity": (
                    sum(tower.get("capacity", 0) for tower in towers) / len(towers) if towers else 0
                ),
                "coverage_density": len(towers) / (radius_km**2),  # towers per km²
                "estimated_max_users": sum(tower.get("capacity", 0) for tower in towers)
                * 0.8,  # 80% capacity
            },
        }

    except Exception as e:
        logger.error(f"Error getting cell tower coverage for {lat}, {lon}: {e}")
        raise HTTPException(
            status_code=500, detail="Failed to retrieve cell tower coverage information"
        )
