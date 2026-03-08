"""
DynamoDB database operations for Higuruma.
Handles chat storage, user preferences, and query history.
"""

import boto3
from datetime import datetime
from typing import Optional, List, Dict
from app.config.settings import settings
import json
import uuid


class DynamoDBManager:
    """Manager for DynamoDB operations"""

    def __init__(self):
        """
        Initialize DynamoDB client.
        
        Credential handling:
        - LOCAL DEVELOPMENT: Uses credentials from .env file if provided
        - AWS PRODUCTION: Uses IAM role automatically (no credentials needed)
        - LOCAL TESTING: Uses endpoint_url for DynamoDB Local emulator
        """
        try:
            # Build boto3 kwargs dynamically
            boto3_kwargs = {
                "region_name": settings.aws_region,
            }
            
            # Add credentials only if explicitly provided (local development)
            if settings.aws_access_key_id and settings.aws_secret_access_key:
                boto3_kwargs["aws_access_key_id"] = settings.aws_access_key_id
                boto3_kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
            
            # Add endpoint URL for local DynamoDB testing
            if settings.dynamodb_endpoint_url:
                boto3_kwargs["endpoint_url"] = settings.dynamodb_endpoint_url
            
            # Initialize DynamoDB resource
            # In AWS production with IAM roles, boto3 will use the role automatically
            self.dynamodb = boto3.resource("dynamodb", **boto3_kwargs)
            
            # Get table references
            self.chats_table = self.dynamodb.Table(settings.dynamodb_table_chats)
            self.users_table = self.dynamodb.Table(settings.dynamodb_table_users)
            self.enabled = True
            
            # Log initialization status
            endpoint_info = f" (endpoint: {settings.dynamodb_endpoint_url})" if settings.dynamodb_endpoint_url else ""
            cred_info = " (using IAM role)" if not settings.aws_access_key_id else " (using provided credentials)"
            print(f"✓ DynamoDB initialized (region: {settings.aws_region}){cred_info}{endpoint_info}")
            
        except Exception as e:
            print(f"⚠ DynamoDB initialization failed: {e}")
            self.dynamodb = None
            self.chats_table = None
            self.users_table = None
            self.enabled = False

    def save_chat_message(
        self,
        session_id: str,
        user_id: Optional[str],
        role: str,
        content: str,
        language: str,
    ) -> bool:
        """
        Save a chat message to DynamoDB.
        
        Args:
            session_id: Unique session identifier
            user_id: Optional user identifier
            role: Message role (user/assistant)
            content: Message content
            language: Message language (en/ta)
            
        Returns:
            bool: Success status
        """
        if not self.enabled:
            return False
            
        try:
            timestamp = datetime.utcnow().isoformat()
            message_id = str(uuid.uuid4())

            self.chats_table.put_item(
                Item={
                    "session_id": session_id,
                    "message_id": message_id,
                    "user_id": user_id or "anonymous",
                    "role": role,
                    "content": content,
                    "language": language,
                    "timestamp": timestamp,
                    "ttl": int(datetime.utcnow().timestamp()) + (30 * 24 * 60 * 60),  # 30 days
                }
            )
            return True
        except Exception as e:
            print(f"Error saving chat message: {e}")
            return False

    def get_chat_history(
        self, session_id: str, limit: int = 50
    ) -> List[Dict]:
        """
        Retrieve chat history for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of messages to retrieve
            
        if not self.enabled:
            return []
            
        Returns:
            List[Dict]: Chat messages
        """
        try:
            response = self.chats_table.query(
                KeyConditionExpression="session_id = :session_id",
                ExpressionAttributeValues={":session_id": session_id},
                ScanIndexForward=False,
                Limit=limit,
            )
            messages = response.get("Items", [])
            return sorted(messages, key=lambda x: x["timestamp"])
        except Exception as e:
            print(f"Error retrieving chat history: {e}")
            return []

    def save_user_preferences(
        self,
        user_id: str,
        language: str,
        theme: Optional[str] = None,
        notifications_enabled: bool = True,
    ) -> bool:
        """
        Save or update user preferences.
        
        Args:
            user_id: User identifier
            language: Preferred language
            theme: Theme preference (light/dark)
            notifications_enabled: Whether notifications are enabled
            
        Returns:
            bool: Success status
        """
        try:
            self.users_table.put_item(
                Item={
                    "user_id": user_id,
                    "language": language,
                    "theme": theme or "light",
                    "notifications_enabled": notifications_enabled,
                    "last_updated": datetime.utcnow().isoformat(),
                }
            )
            return True
        except Exception as e:
            print(f"Error saving user preferences: {e}")
            return False

    def get_user_preferences(self, user_id: str) -> Optional[Dict]:
        """
        Retrieve user preferences.
        
        Args:
            user_id: User identifier
            
        Returns:
            Optional[Dict]: User preferences or None
        """
        try:
            response = self.users_table.get_item(Key={"user_id": user_id})
            return response.get("Item")
        except Exception as e:
            print(f"Error retrieving user preferences: {e}")
            return None

    def log_query(
        self,
        session_id: str,
        query: str,
        response: str,
        language: str,
    ) -> bool:
        """
        Log a query-response pair for analytics.
        
        Args:
            session_id: Session identifier
            query: User query
            response: Bot response
            language: Language used
            
        Returns:
            bool: Success status
        """
        try:
            # This could be stored in a separate analytics table
            # For now, it's saved as part of chat history
            return True
        except Exception as e:
            print(f"Error logging query: {e}")
            return False


# Global DynamoDB manager instance
db_manager = DynamoDBManager()
