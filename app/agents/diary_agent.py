from typing import List
import logging

from pydantic import BaseModel, Field

from app.config import get_gemini_client
from app.prompts.diary_prompts import GRAMMAR_CHECK_PROMPT, POLISH_PROMPT, VOCAB_PROMPT

logger = logging.getLogger(__name__)

# Define the expected JSON response structure using Pydantic
class PolishResponse(BaseModel):
    polished_versions: List[str] = Field(
        description="List of 3 polished text versions"
    )

class VocabResponse(BaseModel):
    vocab_list: List[str] = Field(
        description="List of 10 useful vocabulary words at most"
    )
    
def check_grammar(original_text: str) -> str:
    """
    Check the grammar of the supplied text using Gemini.
    """
    client = get_gemini_client()
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=GRAMMAR_CHECK_PROMPT.format(original_text=original_text),
    )

    if response.text is None:
        logger.error("Gemini returned no text for the grammar check.")
        raise ValueError("Gemini returned no text for the grammar check.")

    return response.text

def polish_text(original_text: str, selected_text: str) -> List[str]:
    """Generates 3 polished versions of the selected text using Gemini 
    and returns them as a list.
    """
    client = get_gemini_client()

    # 1. Use structured output
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=POLISH_PROMPT.format(
            original_text=original_text, selected_text=selected_text
        ),
        config={
            "response_mime_type": "application/json",
            "response_schema": PolishResponse,
        },
    )

    # 2. Parse and validate the response using the Pydantic model
    result = PolishResponse.model_validate_json(response.text)
    return result.polished_versions

def make_vocab_list(selected_text: str) -> List[str]:
    """
    Generates a list of 10 useful vocabulary words from the selected text 
    using Gemini and returns them as a list.
    """
    client = get_gemini_client()

    # 1. Use structured output
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=VOCAB_PROMPT.format(selected_text=selected_text),
        config={
            "response_mime_type": "application/json",
            "response_schema": VocabResponse,
        },
    )

    # 2. Parse and validate the response using the Pydantic model
    result = VocabResponse.model_validate_json(response.text)
    return result.vocab_list
