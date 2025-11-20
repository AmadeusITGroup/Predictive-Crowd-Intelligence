import logging
from typing import List

from fastapi import APIRouter, HTTPException

from app.data.popular_cities import POPULAR_CITIES

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/popular", response_model=List[str], summary="Get a list of popular cities")
def get_popular_cities() -> List[str]:
    """
    Retrieve a list of 100 popular cities to populate selection dropdowns in the frontend.
    """
    try:
        if not POPULAR_CITIES or not isinstance(POPULAR_CITIES, list):
            logger.error("POPULAR_CITIES data is missing or not a list.")
            raise HTTPException(status_code=500, detail="Popular cities data is unavailable.")
        return POPULAR_CITIES
    except Exception as e:
        logger.exception(f"An unexpected error occurred while fetching popular cities: {e}")
        raise HTTPException(status_code=500, detail="An internal server error occurred.")
