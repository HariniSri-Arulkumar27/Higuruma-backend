"""
Example: Enhanced Chat Integration with Indian Law Dataset

This file demonstrates how to integrate the HuggingFace Indian law dataset
with the chatbot to provide more accurate, cited legal responses.

IMPORTANT: This is an example/reference file. The actual integration should
be done in your main chat.py route file.
"""

from typing import List, Dict
from app.services.dataset_loader import get_dataset_loader
from app.services.llm_service import llm_service
from app.models.schemas import ChatRequest, BotResponse, LegalReference


def format_law_context(laws: List[Dict]) -> str:
    """
    Format relevant laws into a context string for the AI model.
    
    Args:
        laws: List of law records from dataset search
        
    Returns:
        str: Formatted context string
    """
    if not laws:
        return ""
    
    context = "\n\n=== Relevant Legal References ===\n"
    
    for i, law in enumerate(laws, 1):
        # Extract common fields (adjust based on actual dataset structure)
        section = law.get('section', law.get('Section', 'N/A'))
        law_name = law.get('law', law.get('Law', 'N/A'))
        title = law.get('title', law.get('Title', ''))
        description = law.get('description', law.get('Description', ''))
        
        context += f"\n{i}. Section {section} ({law_name})"
        if title:
            context += f": {title}"
        context += f"\n   {description[:300]}"
        if len(description) > 300:
            context += "..."
        context += "\n"
    
    context += "\n=================================\n"
    return context


def extract_legal_references_from_dataset(laws: List[Dict]) -> List[LegalReference]:
    """
    Convert dataset results to LegalReference objects.
    
    Args:
        laws: List of law records from dataset
        
    Returns:
        List[LegalReference]: List of legal references
    """
    references = []
    
    for law in laws:
        section = str(law.get('section', law.get('Section', '')))
        act = str(law.get('law', law.get('Law', '')))
        description = str(law.get('description', law.get('Description', '')))[:200]
        
        if section:  # Only add if we have a section number
            references.append(
                LegalReference(
                    section=section,
                    act=act,
                    description=description
                )
            )
    
    return references


async def enhanced_chat_with_dataset(request: ChatRequest) -> BotResponse:
    """
    Enhanced chat function that uses the Indian law dataset.
    
    This function:
    1. Searches the dataset for relevant laws
    2. Adds law context to the query
    3. Gets response from ML model
    4. Enriches response with dataset references
    
    Args:
        request: ChatRequest with user message
        
    Returns:
        BotResponse: Enhanced response with dataset references
    """
    # Step 1: Search the dataset for relevant laws
    loader = get_dataset_loader()
    relevant_laws = []
    
    if loader.is_loaded:
        relevant_laws = loader.search_law(request.message, top_k=3)
    
    # Step 2: Format law context
    law_context = format_law_context(relevant_laws)
    
    # Step 3: Enhance the query with law context
    # Option A: Add context directly to the user message
    enhanced_message = request.message
    if law_context:
        enhanced_message += law_context
    
    # Step 4: Get response from ML model
    response = llm_service.get_legal_response(
        query=enhanced_message,
        language=request.language,
        conversation_history=None  # Add if you track history
    )
    
    # Step 5: Enrich response with dataset references
    if relevant_laws:
        dataset_references = extract_legal_references_from_dataset(relevant_laws)
        
        # Merge with existing references (avoid duplicates)
        existing_sections = {ref.section for ref in response.legal_references}
        for ref in dataset_references:
            if ref.section not in existing_sections:
                response.legal_references.append(ref)
    
    # Step 6: Add confidence boost if dataset found relevant laws
    if relevant_laws and relevant_laws[0].get('relevance_score', 0) > 0.7:
        # High relevance in dataset = higher confidence
        response.confidence = min(response.confidence + 0.1, 0.99)
    
    return response


async def dataset_only_response(query: str, language: str) -> BotResponse:
    """
    Generate response using only the dataset (no ML model).
    Useful as a fallback or for simple queries.
    
    Args:
        query: User's question
        language: Response language
        
    Returns:
        BotResponse: Response based only on dataset
    """
    loader = get_dataset_loader()
    
    if not loader.is_loaded:
        return BotResponse(
            response="Law database is not available at the moment.",
            language=language,
            legal_references=[],
            confidence=0.0
        )
    
    # Search dataset
    results = loader.search_law(query, top_k=3)
    
    if not results:
        return BotResponse(
            response="I couldn't find specific information about that in the law database. Please try rephrasing your question or consult a legal professional.",
            language=language,
            legal_references=[],
            confidence=0.3
        )
    
    # Build response from top result
    top_result = results[0]
    section = top_result.get('section', '')
    law = top_result.get('law', '')
    description = top_result.get('description', '')
    relevance = top_result.get('relevance_score', 0)
    
    response_text = f"Based on Indian law:\n\n"
    response_text += f"Section {section} of {law}:\n\n"
    response_text += description
    
    # Add disclaimer
    response_text += "\n\nDisclaimer: This is general legal information. Please consult a qualified lawyer for specific advice."
    
    # Extract references
    references = extract_legal_references_from_dataset(results)
    
    return BotResponse(
        response=response_text,
        language=language,
        legal_references=references,
        confidence=relevance
    )


def should_use_dataset_enrichment(query: str) -> bool:
    """
    Decide whether to use dataset enrichment for a query.
    
    Some queries benefit more from dataset enrichment than others.
    
    Args:
        query: User's question
        
    Returns:
        bool: True if dataset enrichment should be used
    """
    query_lower = query.lower()
    
    # Keywords that indicate legal information queries
    legal_keywords = [
        'section', 'ipc', 'bns', 'law', 'legal', 'punishment',
        'offense', 'crime', 'article', 'constitution', 'act',
        'rights', 'penalty', 'bail', 'court', 'charge'
    ]
    
    # Check if query contains legal keywords
    has_legal_keywords = any(keyword in query_lower for keyword in legal_keywords)
    
    # Check if query is asking about specific provisions
    is_specific_query = any(term in query_lower for term in ['what is', 'explain', 'tell me about'])
    
    # Don't use for very general questions
    is_too_general = any(term in query_lower for term in ['hello', 'hi', 'how are you', 'who are you'])
    
    return has_legal_keywords or (is_specific_query and not is_too_general)


# ============================================================================
# USAGE EXAMPLE IN YOUR ACTUAL chat.py FILE
# ============================================================================

"""
To integrate this into your actual chat endpoint, modify backend/app/routes/chat.py:

from app.examples.chat_integration_example import (
    enhanced_chat_with_dataset,
    should_use_dataset_enrichment
)

@router.post("/chat")
async def chat(request: ChatRequest):
    # Use dataset enrichment for legal queries
    if should_use_dataset_enrichment(request.message):
        response = await enhanced_chat_with_dataset(request)
    else:
        # Use regular ML model without dataset
        response = llm_service.get_legal_response(
            query=request.message,
            language=request.language
        )
    
    return response
"""


# ============================================================================
# ADVANCED: HYBRID APPROACH
# ============================================================================

async def hybrid_response(query: str, language: str) -> BotResponse:
    """
    Hybrid approach: Combine dataset search with ML model response.
    
    1. Get structured data from dataset
    2. Get natural language explanation from ML model
    3. Combine both for best results
    
    Args:
        query: User's question
        language: Response language
        
    Returns:
        BotResponse: Hybrid response
    """
    loader = get_dataset_loader()
    
    # Get dataset results
    dataset_results = []
    if loader.is_loaded:
        dataset_results = loader.search_law(query, top_k=2)
    
    # Get ML model response
    ml_response = llm_service.get_legal_response(
        query=query,
        language=language
    )
    
    # If we have high-confidence dataset results, prepend them
    if dataset_results and dataset_results[0].get('relevance_score', 0) > 0.7:
        dataset_section = f"\n\nRelevant Section:\n"
        dataset_section += f"Section {dataset_results[0].get('section')} "
        dataset_section += f"({dataset_results[0].get('law')}): "
        dataset_section += dataset_results[0].get('description', '')[:300]
        
        # Prepend to ML response
        ml_response.response = dataset_section + "\n\n" + ml_response.response
        
        # Add dataset references
        dataset_refs = extract_legal_references_from_dataset(dataset_results)
        for ref in dataset_refs:
            if ref.section not in [r.section for r in ml_response.legal_references]:
                ml_response.legal_references.append(ref)
        
        # Boost confidence
        ml_response.confidence = min(ml_response.confidence + 0.15, 0.95)
    
    return ml_response


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    """Quick test of the integration functions."""
    import asyncio
    
    async def test():
        print("Testing enhanced chat integration...")
        
        test_query = "What is Section 302 IPC?"
        
        # Test dataset search
        loader = get_dataset_loader()
        if loader.is_loaded:
            results = loader.search_law(test_query, top_k=2)
            print(f"\nDataset results for '{test_query}':")
            print(f"Found {len(results)} results")
            
            if results:
                context = format_law_context(results)
                print("\nFormatted context:")
                print(context)
        
        print("\n✓ Integration test complete")
    
    asyncio.run(test())
