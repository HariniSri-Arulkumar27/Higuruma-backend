"""
Configuration settings for Higuruma backend.
Handles environment variables and application config.

This module provides a comprehensive settings class that loads configuration
from environment variables (.env file locally, AWS environment variables in production).

For production AWS deployment, use IAM roles for DynamoDB access instead of 
storing AWS credentials. AWS credentials should only be stored in .env for local development.
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Supports two deployment modes:
    - LOCAL DEVELOPMENT: Uses .env file for all configuration
    - AWS PRODUCTION: Uses IAM roles for AWS access, environment variables for app config
    """

    # ============================================================================
    # APPLICATION METADATA (Used: Local & Production)
    # ============================================================================
    app_name: str = "Higuruma"
    app_version: str = "1.0.0"
    environment: str = "development"  # "development" or "production"

    # ============================================================================
    # API CONFIGURATION (Used: Local & Production)
    # ============================================================================
    api_prefix: str = "/api/v1"
    debug: bool = False

    # ============================================================================
    # ML MODEL CONFIGURATION (Used: Local & Production)
    # Path to ML models and training datasets
    # ============================================================================
    ml_model_dir: str = "models"
    ml_dataset_dir: str = "ml_dataset"

    # ============================================================================
    # AI/LLM CONFIGURATION (Used: Local & Production - Optional)
    # For integrations with external AI services (e.g., OpenAI)
    # ============================================================================
    openai_api_key: Optional[str] = None
    openai_model: Optional[str] = None

    # ============================================================================
    # AWS CONFIGURATION (Used: Local & Production)
    # 
    # IMPORTANT: AWS Credentials Handling
    # - LOCAL DEVELOPMENT: Set aws_access_key_id and aws_secret_access_key in .env
    # - AWS PRODUCTION: Do NOT set credentials. Use IAM roles instead.
    #   The AWS SDK will automatically use the IAM role assigned to the ECS task/Lambda/EC2 instance.
    # ============================================================================
    aws_region: str = "us-east-1"
    
    # LOCAL ONLY: AWS credentials for development (use IAM roles in production)
    # These should NEVER be committed to version control. Always use .env file.
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None

    # ============================================================================
    # DYNAMODB CONFIGURATION (Used: Local & Production)
    # 
    # TABLE NAMES: Used in both local and production
    # ENDPOINT URL: Used only for local development with DynamoDB Local emulator
    # ============================================================================
    dynamodb_table_chats: str = "higuruma-chats"
    dynamodb_table_users: str = "higuruma-users"
    
    # LOCAL ONLY: DynamoDB endpoint URL for local testing
    # Example: "http://localhost:8000" when running DynamoDB Local
    # In AWS production, leave this None (SDK will use actual DynamoDB service)
    dynamodb_endpoint_url: Optional[str] = None

    # ============================================================================
    # CORS CONFIGURATION (Used: Local & Production)
    # Specifies which origins can access this API
    # ============================================================================
    cors_origins: List[str] = [
        "http://localhost:5173",      # Vite dev server (default port)
        "http://localhost:3000",      # React dev server (alternative port)
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]
    cors_allow_credentials: bool = True
    cors_allow_methods: List[str] = ["*"]
    cors_allow_headers: List[str] = ["*"]

    # ============================================================================
    # RATE LIMITING CONFIGURATION (Used: Local & Production)
    # Controls API rate limiting per user/IP
    # ============================================================================
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    class Config:
        """Pydantic configuration for settings loading."""
        env_file = ".env"
        case_sensitive = False
        # Allow loading from environment variables even if .env doesn't exist
        # Useful for AWS Lambda, ECS, or other containerized environments
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """
    Return cached Settings instance.
    
    This function is useful for dependency injection in FastAPI routes:
    
    Example:
        from fastapi import Depends
        from backend.app.config.settings import get_settings
        
        @app.get("/config")
        def get_config(settings: Settings = Depends(get_settings)):
            return {"environment": settings.environment}
    
    Returns:
        Settings: Cached settings instance
    """
    return Settings()


# Create global settings instance
# Use this for simple imports: from settings import settings
settings = get_settings()
