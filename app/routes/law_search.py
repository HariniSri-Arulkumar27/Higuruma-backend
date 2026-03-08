"""
Law Search API endpoints.
Provides search functionality for the Indian law dataset.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from app.services.dataset_loader import get_dataset_loader
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


class LawSearchResult(BaseModel):
    """Schema for a single law search result."""
    relevance_score: float = Field(..., description="Relevance score (0-1)")
    # Additional fields will be dynamic based on dataset structure


class LawSearchResponse(BaseModel):
    """Schema for law search response."""
    query: str = Field(..., description="The search query")
    results: List[Dict] = Field(..., description="List of matching law records")
    total_results: int = Field(..., description="Number of results returned")


class DatasetInfoResponse(BaseModel):
    """Schema for dataset information response."""
    loaded: bool
    total_records: Optional[int] = None
    columns: Optional[List[str]] = None
    message: Optional[str] = None


@router.get("/search-law", response_model=LawSearchResponse)
async def search_law(
    query: str = Query(..., min_length=1, description="Search query or legal question"),
    limit: int = Query(3, ge=1, le=20, description="Number of results to return")
):
    """
    Search the Indian law dataset for relevant legal information.
    
    Parameters:
    - **query**: Your search query or legal question
    - **limit**: Number of results to return (1-20, default: 3)
    
    Returns:
    - JSON with matching law records and relevance scores
    
    Example:
    ```
    GET /api/v1/search-law?query=self%20defense&limit=3
    ```
    """
    try:
        # Get the dataset loader instance
        loader = get_dataset_loader()
        
        # Check if dataset is loaded
        if not loader.is_loaded:
            raise HTTPException(
                status_code=503,
                detail="Law dataset is not available. Please check server logs."
            )
        
        # Perform the search
        results = loader.search_law(query, top_k=limit)
        
        return LawSearchResponse(
            query=query,
            results=results,
            total_results=len(results)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in search_law endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during search: {str(e)}"
        )


@router.get("/dataset-info", response_model=DatasetInfoResponse)
async def get_dataset_info():
    """
    Get information about the loaded law dataset.
    
    Returns:
    - Dataset metadata including number of records and available fields
    
    Example:
    ```
    GET /api/v1/dataset-info
    ```
    """
    try:
        loader = get_dataset_loader()
        info = loader.get_dataset_info()
        
        return DatasetInfoResponse(**info)
        
    except Exception as e:
        logger.error(f"Error in dataset_info endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred: {str(e)}"
        )


@router.get("/law-by-section")
async def get_law_by_section(
    section: str = Query(..., description="Section number to search for")
):
    """
    Get a specific law by section number.
    
    Parameters:
    - **section**: Section number (e.g., "302", "IPC 302", etc.)
    
    Returns:
    - JSON with the matching law record
    
    Example:
    ```
    GET /api/v1/law-by-section?section=302
    ```
    """
    try:
        loader = get_dataset_loader()
        
        if not loader.is_loaded:
            raise HTTPException(
                status_code=503,
                detail="Law dataset is not available"
            )
        
        result = loader.get_by_section(section)
        
        if result is None:
            raise HTTPException(
                status_code=404,
                detail=f"No law found for section: {section}"
            )
        
        return {
            "section": section,
            "result": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in law_by_section endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred: {str(e)}"
        )
