"""
Translation service for multilingual support.
Handles Tamil-English translation for chat content.
"""

from app.models.schemas import LanguageEnum
from typing import Tuple
from app.config.settings import settings

# OpenAI import is optional (legacy feature)
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class TranslationService:
    """Service for text translation"""

    def __init__(self):
        """Initialize translation service"""
        if OPENAI_AVAILABLE and settings.openai_api_key:
            openai.api_key = settings.openai_api_key

    def translate_text(
        self, text: str, source_lang: LanguageEnum, target_lang: LanguageEnum
    ) -> str:
        """
        Translate text between Tamil and English.
        
        Args:
            text: Text to translate
            source_lang: Source language
            target_lang: Target language
            
        Returns:
            str: Translated text
        """
        if source_lang == target_lang:
            return text

        try:
            lang_names = {
                LanguageEnum.EN: "English",
                LanguageEnum.TA: "Tamil",
            }

            prompt = f"""Translate the following {lang_names[source_lang]} text to {lang_names[target_lang]}. 
Maintain legal terminology accuracy and keep the meaning precise. 
Only provide the translated text without any explanation.

Text: {text}"""

            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=2000,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            print(f"Error translating text: {e}")
            return text  # Return original if translation fails

    def detect_language_intent(self, text: str) -> LanguageEnum:
        """
        Detect the likely language of input text.
        
        Args:
            text: Text to detect language from
            
        Returns:
            LanguageEnum: Detected language
        """
        # Simple heuristic detection
        tamil_indicators = ["ஆ", "இ", "உ", "எ", "ஒ"]  # Tamil vowels
        english_indicators = [chr(i) for i in range(97, 123)]  # a-z

        tamil_count = sum(1 for char in text if char in tamil_indicators)
        english_count = sum(1 for char in text if char.lower() in english_indicators)

        if tamil_count > english_count:
            return LanguageEnum.TA
        else:
            return LanguageEnum.EN


# Global translation service instance
translation_service = TranslationService()
