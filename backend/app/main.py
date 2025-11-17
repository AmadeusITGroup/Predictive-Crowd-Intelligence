import logging
import os
import platform
import sys

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.requests import Request as StarletteRequest

from app.api import api_router  # Updated import path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler("app.log")],
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Predictive Crowd Intelligence API",
    description=(
        "AI-powered predictive analytics and crowd forecasting for "
        "smart tourism and urban planning"
    ),
    version="1.0.0",
)


@app.on_event("startup")
async def startup_event():
    """Log application startup information."""
    logger.info(
        """
    ==================================================
    Starting Predictive Crowd Intelligence API
    ==================================================
    Python Version: %s
    Platform: %s
    Working Directory: %s
    Python Path: %s
    Environment Variables: %s
    ==================================================
    """,
        sys.version,
        platform.platform(),
        os.getcwd(),
        os.environ.get("PYTHONPATH", "Not set"),
        {k: v for k, v in os.environ.items() if k.startswith(("API_", "PYTHON", "UVICORN"))},
    )

    # Log loaded modules using importlib.metadata (modern approach)
    try:
        from importlib.metadata import distributions

        installed_packages = {dist.metadata["Name"]: dist.version for dist in distributions()}
        logger.info("Installed packages: %s", installed_packages)
    except ImportError:
        logger.warning("Could not load package information - importlib.metadata not available")


# Set up CORS with more specific settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Previous frontend port
        "http://localhost:5174",  # Vite default port
        "http://localhost:5175",  # Current frontend port
        "http://localhost:5176",  # Additional Vite port
        "http://localhost:5177",  # Additional Vite port
        "http://localhost:5178",  # Additional Vite port
        "http://localhost:5179",  # Current frontend port
        "http://127.0.0.1:5174",  # Vite default port (alternative)
        "http://localhost:8000",  # Backend port (for direct access)
        "http://127.0.0.1:8000",  # Backend port (alternative)
    ],
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
    expose_headers=["*"],  # Expose all headers to the client
    max_age=600,  # Cache preflight request for 10 minutes
)

# Include API router
# Using empty prefix since we're already handling versioning in the API router
app.include_router(api_router, prefix="")


@app.get("/")
async def root():
    logger.info("Root endpoint accessed")
    return {
        "message": "Welcome to the Predictive Crowd Intelligence API",
        "documentation": "/docs",
        "version": "0.1.0",
    }


# Add middleware for logging requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"Request: {request.method} {request.url}")
    try:
        response = await call_next(request)
        logger.info(f"Response status: {response.status_code}")
        return response
    except Exception as e:
        logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )


# Add exception handler for validation errors
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(f"Request validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    origin = request.headers.get("origin", "*")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error", "message": str(exc)},
        headers={
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        },
    )


# Add middleware to ensure CORS headers are included in all responses
@app.middleware("http")
async def add_cors_headers(request: StarletteRequest, call_next):
    response = await call_next(request)
    origin = request.headers.get("origin", "*")

    # Add CORS headers to the response
    response.headers["Access-Control-Allow-Origin"] = origin
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"

    return response
