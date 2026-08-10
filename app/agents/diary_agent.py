from typing import List
import logging

from google.genai import errors as genai_errors
from pydantic import BaseModel, Field, ValidationError

from app.config import get_gemini_client
from app.prompts.diary_prompts import GRAMMAR_CHECK_PROMPT, POLISH_PROMPT, VOCAB_PROMPT
from app.schemas.state import VocabularyItem

logger = logging.getLogger(__name__)


class GeminiServiceError(Exception):
    """Raised when the Gemini API call fails or returns an unusable response."""


# Define the expected JSON response structure using Pydantic
class GrammarCheckResponse(BaseModel):
    corrected_text: str = Field(description="The grammar-corrected version of the text")
    explanation: str = Field(
        description="A concise Japanese explanation of what was corrected and why"
    )


class PolishResponse(BaseModel):
    polished_versions: List[str] = Field(
        description="List of 3 polished text versions"
    )

class VocabularyItemResponse(BaseModel):
    word: str = Field(description="English vocabulary word or phrase")
    meaning_ja: str = Field(description="Concise Japanese meaning")


class VocabResponse(BaseModel):
    vocab_list: list[VocabularyItemResponse] = Field(
        min_length=1,
        max_length=10,
        description="Useful vocabulary with Japanese meanings",
    )
    
def check_grammar(original_text: str) -> tuple[str, str]:
    """
    Check the grammar of the supplied text using Gemini.
    Returns a (corrected_text, explanation) tuple.
    """
    client = get_gemini_client()

    try:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=GRAMMAR_CHECK_PROMPT.format(original_text=original_text),
            config={
                "response_mime_type": "application/json",
                "response_schema": GrammarCheckResponse,
            },
        )
    except genai_errors.APIError as e:
        logger.error(f"Gemini API error during grammar check: {e}")
        raise GeminiServiceError("Failed to check grammar due to an upstream API error.") from e

    try:
        result = GrammarCheckResponse.model_validate_json(response.text)
    except ValidationError as e:
        logger.error(f"Failed to parse Gemini grammar check response: {e}")
        raise GeminiServiceError("Received an unexpected response format while checking grammar.") from e

    return result.corrected_text, result.explanation

def polish_text(original_text: str, grammar_checked_text: str) -> List[str]:
    """Generate 3 polished versions of the grammar-checked diary using Gemini.
    and returns them as a list.
    """
    client = get_gemini_client()

    # 1. Use structured output
    try:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=POLISH_PROMPT.format(
                original_text=original_text,
                grammar_checked_text=grammar_checked_text,
            ),
            config={
                "response_mime_type": "application/json",
                "response_schema": PolishResponse,
            },
        )
    except genai_errors.APIError as e:
        logger.error(f"Gemini API error during polishing: {e}")
        raise GeminiServiceError("Failed to generate polished text due to an upstream API error.") from e

    # 2. Parse and validate the response using the Pydantic model
    try:
        result = PolishResponse.model_validate_json(response.text)
    except ValidationError as e:
        logger.error(f"Failed to parse Gemini polish response: {e}")
        raise GeminiServiceError("Received an unexpected response format while generating polished text.") from e

    return result.polished_versions

def make_vocab_list(selected_polish: str) -> list[VocabularyItem]:
    """
    Generate up to 10 useful vocabulary items with Japanese meanings.
    """
    client = get_gemini_client()

    # 1. Use structured output
    try:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=VOCAB_PROMPT.format(selected_polish=selected_polish),
            config={
                "response_mime_type": "application/json",
                "response_schema": VocabResponse,
            },
        )
    except genai_errors.APIError as e:
        logger.error(f"Gemini API error during vocab generation: {e}")
        raise GeminiServiceError("Failed to generate vocabulary list due to an upstream API error.") from e

    # 2. Parse and validate the response using the Pydantic model
    try:
        result = VocabResponse.model_validate_json(response.text)
    except ValidationError as e:
        logger.error(f"Failed to parse Gemini vocab response: {e}")
        raise GeminiServiceError("Received an unexpected response format while generating the vocabulary list.") from e

    return [
        VocabularyItem(
            word=item.word,
            meaning_ja=item.meaning_ja,
        )
        for item in result.vocab_list
    ]
