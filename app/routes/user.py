"""
User preference routes.
Handles user settings and preferences.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.db.dynamodb import db_manager
from typing import Optional

router = APIRouter(prefix="/user", tags=["user"])


class UserPreferences(BaseModel):
    """User preference model"""
    language: str
    theme: Optional[str] = "light"
    notifications_enabled: bool = True


@router.post("/preferences")
async def set_user_preferences(user_id: str, preferences: UserPreferences):
    """
    Set or update user preferences.
    
    Args:
        user_id: User identifier
        preferences: User preference settings
        
    Returns:
        dict: Confirmation
    """
    try:
        success = db_manager.save_user_preferences(
            user_id=user_id,
            language=preferences.language,
            theme=preferences.theme,
            notifications_enabled=preferences.notifications_enabled,
        )

        if success:
            return {
                "status": "success",
                "message": "Preferences saved",
                "user_id": user_id,
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to save preferences")

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error saving preferences: {str(e)}",
        )


@router.get("/preferences/{user_id}")
async def get_user_preferences(user_id: str):
    """
    Retrieve user preferences.
    
    Args:
        user_id: User identifier
        
    Returns:
        dict: User preferences
    """
    try:
        preferences = db_manager.get_user_preferences(user_id)

        if preferences:
            return preferences
        else:
            return {
                "user_id": user_id,
                "language": "en",
                "theme": "light",
                "notifications_enabled": True,
            }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving preferences: {str(e)}",
        )
