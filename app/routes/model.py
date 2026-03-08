"""
ML Model management endpoints.
"""

from fastapi import APIRouter, HTTPException
from app.services.llm_service import llm_service

router = APIRouter()


@router.get("/model/info")
async def get_model_info():
    """
    Get information about the current ML model.
    
    Returns:
        dict: Model information including training status, number of Q&A pairs, categories
    """
    try:
        info = llm_service.get_model_info()
        return {
            "status": "success",
            "data": info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/model/status")
async def get_model_status():
    """
    Check if the ML model is trained and ready to use.
    
    Returns:
        dict: Model status
    """
    try:
        info = llm_service.get_model_info()
        is_trained = info.get('is_trained', False)
        
        if not is_trained:
            return {
                "status": "not_trained",
                "message": "ML model is not trained yet. Please run: python train_model.py",
                "ready": False
            }
        
        return {
            "status": "ready",
            "message": f"Model is trained with {info['num_qa_pairs']} Q&A pairs",
            "ready": True,
            "num_qa_pairs": info['num_qa_pairs'],
            "categories": info['categories']
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
