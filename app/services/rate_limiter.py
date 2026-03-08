"""
Rate limiting service for API protection.
Prevents abuse and ensures fair usage.
"""

from typing import Dict
from datetime import datetime, timedelta
from app.config.settings import settings


class RateLimiter:
    """Rate limiter for API requests"""

    def __init__(self):
        """Initialize rate limiter"""
        self.requests: Dict[str, list] = {}
        self.limit = settings.rate_limit_requests
        self.window = settings.rate_limit_window_seconds

    def is_allowed(self, identifier: str) -> bool:
        """
        Check if request is allowed for identifier.
        
        Args:
            identifier: Client identifier (IP, user_id, etc.)
            
        Returns:
            bool: Whether request is allowed
        """
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window)

        # Initialize if new identifier
        if identifier not in self.requests:
            self.requests[identifier] = []

        # Clean old requests outside window
        self.requests[identifier] = [
            req_time
            for req_time in self.requests[identifier]
            if req_time > window_start
        ]

        # Check if under limit
        if len(self.requests[identifier]) < self.limit:
            self.requests[identifier].append(now)
            return True

        return False

    def get_remaining(self, identifier: str) -> int:
        """
        Get remaining requests for identifier.
        
        Args:
            identifier: Client identifier
            
        Returns:
            int: Remaining requests in current window
        """
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window)

        if identifier not in self.requests:
            return self.limit

        # Clean old requests
        self.requests[identifier] = [
            req_time
            for req_time in self.requests[identifier]
            if req_time > window_start
        ]

        return max(0, self.limit - len(self.requests[identifier]))


# Global rate limiter instance
rate_limiter = RateLimiter()
