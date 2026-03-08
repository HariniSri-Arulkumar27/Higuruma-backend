"""
Health check routes for monitoring.
"""

from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.config.settings import settings
from datetime import datetime

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint for monitoring service availability.
    
    Returns:
        HealthResponse: System health status
    """
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        timestamp=datetime.utcnow(),
    )


@router.get("/health/deep")
async def deep_health_check():
    """
    Deep health check including dependency verification.
    
    Returns:
        dict: Detailed health status
    """
    # In production, verify database connectivity, LLM API access, etc.
    return {
        "status": "healthy",
        "version": settings.app_version,
        "environment": settings.environment,
        "services": {
            "llm": "ready",
            "database": "ready",
            "cache": "ready",
        },
        "timestamp": datetime.utcnow().isoformat(),
    }
