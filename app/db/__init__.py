"""Database module for Higuruma"""
from app.db.dynamodb import DynamoDBManager, db_manager

__all__ = ["DynamoDBManager", "db_manager"]
