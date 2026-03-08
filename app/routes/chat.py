"""
Chat routes for legal Q&A functionality.
No ML model training required - Pure dataset retrieval system.
Integrated with rule-based legal detection for common scenarios.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from app.models.schemas import QueryRequest, BotResponse, LanguageEnum, LegalReference
from app.services.rate_limiter import rate_limiter
from app.services.unified_dataset_loader import get_dataset_loader
from app.services.legal_rules import get_legal_rules_engine
from app.db.dynamodb import db_manager
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


def get_client_id(request: Request) -> str:
    """Extract client identifier from request"""
    return request.client.host if request.client else "unknown"


@router.post("/query", response_model=BotResponse)
async def query_legal_bot(
    request: QueryRequest,
    req: Request,
    client_id: str = Depends(get_client_id),
) -> BotResponse:
    """
    Process a legal query and return bot response.
    Uses dataset-based retrieval - no ML training required!
    """
    # Rate limiting check
    if not rate_limiter.is_allowed(client_id):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Max {rate_limiter.limit} requests per {rate_limiter.window}s",
        )

    try:
        session_id = request.session_id or str(uuid.uuid4())
        rules_engine = get_legal_rules_engine()
        
        # ===== RULE-BASED DETECTION (High Priority) =====
        # Check if query matches any common legal situation
        rule_response = rules_engine.detect_rule(request.query)
        
        if rule_response:
            logger.info(f"Rule triggered: {rule_response.rule_type.value} for query: {request.query[:50]}")
            
            # Convert rule response to legal references
            legal_refs = [
                LegalReference(
                    section=section,
                    title="Rule-Based Legal Response",
                    description=f"IPC Section or Act related to case"
                )
                for section in rule_response.ipc_sections
            ]
            
            return BotResponse(
                response=rule_response.text,
                language=request.language,
                legal_references=legal_refs,
                confidence=rule_response.confidence
            )
        # ===== END RULE-BASED DETECTION =====
        
        dataset_loader = get_dataset_loader()
        
        if not dataset_loader.is_loaded:
            logger.warning("Dataset loader not ready")
            raise HTTPException(
                status_code=503,
                detail="Dataset not loaded. The system is initializing. Please try again."
            )
        
        # Search for relevant laws
        search_results = dataset_loader.search_law(request.query, top_k=3)
        
        if not search_results or search_results[0].get('relevance_score', 0) < 0.25:
            response_text = (
                "📚 **Legal Information Not Found**\n\n"
                "I couldn't find a specific law matching your query. Try:\n\n"
                "1. Using IPC section numbers (e.g., 'Section 302')\n"
                "2. Asking about crimes (theft, murder, assault)\n"
                "3. Asking about rights (self-defense, fundamental rights)\n\n"
                "⚖️ **Disclaimer:** Always consult a qualified lawyer for specific advice."
            )
            
            return BotResponse(
                response=response_text,
                language=request.language,
                legal_references=[],
                confidence=0.0
            )
        
        top_result = search_results[0]
        legal_refs = []
        confidence = top_result.get('relevance_score', 0.5)
        
        # Format JSON dataset response
        if 'section' in top_result and top_result.get('source') == 'JSON Dataset':
            section = top_result.get('section', '')
            title = top_result.get('title', '')
            description = top_result.get('description', '')
            punishment = top_result.get('punishment', '')
            act = top_result.get('act', 'Indian Penal Code')
            
            logger.info(f"Found JSON law: {section}")
            
            response_text = f"📚 **{title}**\n\n"
            response_text += f"**Section:** {section}\n"
            response_text += f"**Act:** {act}\n\n"
            response_text += f"**Description:**\n{description}\n\n"
            
            if punishment and 'n/a' not in punishment.lower():
                response_text += f"**Punishment:**\n{punishment}\n\n"
            
            response_text += "⚖️ **Disclaimer:** This is general legal information. Always consult a qualified lawyer."
            
            legal_refs.append(
                LegalReference(
                    section=section,
                    title=title,
                    description=description[:200] if description else ""
                )
            )
            
            for i, result in enumerate(search_results[1:3], 1):
                if 'section' in result:
                    legal_refs.append(
                        LegalReference(
                            section=result.get('section', ''),
                            title=result.get('title', ''),
                            description=result.get('description', '')[:200]
                        )
                    )
        
        else:
            # HuggingFace Q&A format
            instruction = top_result.get('instruction', '')
            response = top_result.get('response', '')
            
            logger.info(f"Found HuggingFace Q&A: {instruction[:50]}")
            
            response_text = f"📚 **Based on Indian Law:**\n\n{response}\n\n"
            
            if len(search_results) > 1:
                response_text += "**Related Topics:**\n"
                for i, result in enumerate(search_results[1:3], 1):
                    q = result.get('instruction', '')[:100]
                    response_text += f"\n{i}. {q}"
                response_text += "\n\n"
            
            response_text += "⚖️ **Disclaimer:** This is general legal information. Always consult a qualified lawyer."
            
            for i, result in enumerate(search_results[:3], 1):
                legal_refs.append(
                    LegalReference(
                        section=f"Q&A #{i}",
                        title="Indian Law Database",
                        description=result.get('response', '')[:200]
                    )
                )
        
        logger.info(f"Query: {request.query[:50]} | Confidence: {confidence:.1%}")
        
        return BotResponse(
            response=response_text,
            language=request.language,
            legal_references=legal_refs,
            confidence=confidence
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat query error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.get("/info")
async def get_chat_info():
    """Get information about available datasets."""
    loader = get_dataset_loader()
    return {
        "status": "operational" if loader.is_loaded else "initializing",
        "datasets": loader.data_sources,
        "info": loader.get_dataset_info()
    }

