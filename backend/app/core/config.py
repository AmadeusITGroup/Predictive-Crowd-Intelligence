from typing import List, Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # API settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Predictive Crowd Intelligence API"

    # CORS settings
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    # Weather API
    OPENWEATHER_API_KEY: Optional[str] = None

    # Google Maps API
    GOOGLE_MAPS_API_KEY: Optional[str] = None

    # Amadeus API
    AMADEUS_API_KEY: Optional[str] = None
    AMADEUS_API_SECRET: Optional[str] = None

    # Events APIs
    EVENTBRITE_API_KEY: Optional[str] = None
    TICKETMASTER_API_KEY: Optional[str] = None

    # Satellite imagery APIs
    GOOGLE_EARTH_ENGINE_KEY: Optional[str] = None
    SENTINEL_HUB_KEY: Optional[str] = None

    # Transit (OpenTripPlanner)
    OTP_ENDPOINT: str = "http://localhost:8080/otp/routers/default"
    USE_MOCK_TRANSIT: Optional[bool] = None  # None = auto-detect from OTP_ENDPOINT

    # Overcrowding algorithm settings
    MAX_TOURIST_CAPACITY_PERCENT: float = 10.0  # Default 10% of population

    class Config:
        case_sensitive = True
        env_file = ".env"


# Initialize settings
settings = Settings()
