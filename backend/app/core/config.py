from typing import List, Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # API settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Predictive Crowd Intelligence API"

    # CORS settings
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    # Google Maps API settings
    GOOGLE_MAPS_API_KEY: Optional[str] = None

    # Amadeus API settings
    AMADEUS_API_KEY: Optional[str] = None
    AMADEUS_API_SECRET: Optional[str] = None

    # Overcrowding algorithm settings
    MAX_TOURIST_CAPACITY_PERCENT: float = 10.0  # Default 10% of population

    class Config:
        case_sensitive = True
        env_file = ".env"


# Initialize settings
settings = Settings()
