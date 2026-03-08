"""
LLM (Large Language Model) service for legal reasoning.
Integration with Custom ML Model for contextual legal understanding.
"""

from app.services.ml_model_service import LegalMLModel
from app.config.settings import settings
from app.models.schemas import LanguageEnum, BotResponse, LegalReference
from typing import Optional, List
import json
import re
import logging

logger = logging.getLogger(__name__)


class LLMService:
    """Service for ML Model operations"""

    def __init__(self):
        """Initialize ML Model"""
        logger.info("Initializing ML Model Service...")
        self.ml_model = LegalMLModel(
            model_dir=settings.ml_model_dir,
            dataset_dir=settings.ml_dataset_dir
        )
        
        if not self.ml_model.is_trained():
            logger.warning("⚠ ML Model not trained yet! Please train the model first.")
            logger.warning("Run: python train_model.py")
        else:
            info = self.ml_model.get_model_info()
            logger.info(f"✓ ML Model loaded: {info['num_qa_pairs']} Q&A pairs, {info['num_categories']} categories")

    def get_legal_response(
        self,
        query: str,
        language: LanguageEnum = LanguageEnum.EN,
        conversation_history: Optional[List[dict]] = None,
    ) -> BotResponse:
        """
        Get legal response from ML Model for a user query.
        
        Args:
            query: User's legal question
            language: Language of response (en/ta)
            conversation_history: Previous conversation context
            
        Returns:
            BotResponse: Structured legal response with references
        """
        try:
            # Check if model is trained
            if not self.ml_model.is_trained():
                return BotResponse(
                    response=(
                        "The ML model is not trained yet. Please train the model by running:\n"
                        "python train_model.py\n\n"
                        "You need to provide training data in the ml_dataset folder."
                    ),
                    language=language,
                    legal_references=[],
                    confidence=0.0,
                )

            effective_language = self._detect_language(query)

            if self._is_non_indian_law_query(query):
                return BotResponse(
                    response="I am designed to provide information only about Indian laws.",
                    language=effective_language,
                    legal_references=[],
                    confidence=0.99,
                )

            # Get answer from ML model
            ml_result = self.ml_model.get_answer(query, top_k=3)
            
            response_text = ml_result['answer']
            confidence = ml_result['confidence']
            
            # Format response based on language
            formatted_response = self._format_response(
                response_text,
                ml_result,
                effective_language
            )
            
            # Extract legal references
            legal_references = []
            for ref in ml_result.get('references', []):
                legal_references.append(
                    LegalReference(
                        section=ref.get('section', ''),
                        act=ref.get('act', ''),
                        description=ref.get('description', '')
                    )
                )

            return BotResponse(
                response=formatted_response,
                language=effective_language,
                legal_references=legal_references,
                confidence=confidence,
            )

        except Exception as e:
            logger.exception(f"Error getting legal response: {e}")
            return BotResponse(
                response=f"I encountered an error processing your query: {str(e)}",
                language=language,
                legal_references=[],
                confidence=0.0,
            )

    def _detect_language(self, query: str) -> LanguageEnum:
        """
        Detect query language between Tamil and English.
        """
        tamil_chars = re.findall(r"[\u0B80-\u0BFF]", query)
        if tamil_chars:
            return LanguageEnum.TA
        return LanguageEnum.EN

    def _is_non_indian_law_query(self, query: str) -> bool:
        """
        Detect if query is asking for non-Indian law content.
        """
        normalized = query.lower()
        blocked_patterns = [
            r"\bus law\b",
            r"\busa law\b",
            r"\bunited states law\b",
            r"\buk law\b",
            r"\bunited kingdom law\b",
            r"\bforeign law\b",
            r"\binternational law\b",
            r"\bcanada law\b",
            r"\baustralia law\b",
            r"\bimmigration\b.*\b(us|usa|uk|canada|australia|europe)\b",
            r"\bconstitution\b.*\b(us|usa|uk|canada|australia|france|germany)\b",
        ]
        return any(re.search(pattern, normalized) for pattern in blocked_patterns)

    def _format_response(
        self, 
        response_text: str, 
        ml_result: dict, 
        language: LanguageEnum
    ) -> str:
        """
        Format ML model response with confidence and disclaimer.
        
        Args:
            response_text: Raw response from ML model
            ml_result: Full ML model result with metadata
            language: Response language
            
        Returns:
            str: Formatted response
        """
        confidence = ml_result.get('confidence', 0.5)
        category = ml_result.get('category', 'general')
        
        # Add confidence warning if low
        if confidence < 0.6:
            if language == LanguageEnum.TA:
                disclaimer = "\n\n⚠ குறிப்பு: இந்த பதில் குறைந்த நம்பிக்கை மதிப்பீட்டைக் கொண்டுள்ளது. தயவுசெய்து தகுதிவாய்ந்த வழக்கறிஞரை அணுகவும்."
            else:
                disclaimer = "\n\n⚠ Note: This answer has a low confidence score. Please consult a qualified lawyer for accurate advice."
            response_text += disclaimer
        
        # Add general disclaimer
        if language == LanguageEnum.TA:
            final_disclaimer = "\n\nபொறுப்புத்துறப்பு: Higuruma பொதுவான சட்ட தகவல்களை வழங்குகிறது மற்றும் தொழில்முறை சட்ட ஆலோசனைக்கு மாற்றாக இல்லை."
        else:
            final_disclaimer = "\n\nDisclaimer: Higuruma provides general legal information and is not a substitute for professional legal advice."
        
        response_text += final_disclaimer
        
        return response_text

    def get_model_info(self) -> dict:
        """
        Get information about the ML model.
        
        Returns:
            dict: Model information
        """
        return self.ml_model.get_model_info()


# Global LLM service instance
llm_service = LLMService()
