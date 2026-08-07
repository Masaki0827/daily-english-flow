from functools import lru_cache
import logging
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
logger = logging.getLogger(__name__)


@lru_cache
def get_gemini_client():
    """
    Returns a Gemini client instance using the API key from the environment variables.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    try:
        client = genai.Client(api_key=api_key)
        return client
    except Exception as e:
        logger.error(f"Error occurred while initializing Gemini client: {e}")
        raise
