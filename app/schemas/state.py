from typing import TypedDict, Optional, List

class DiaryState(TypedDict):
    original_text: str                      # Original text input by the user
    grammar_checked_text: Optional[str]     # text checked by Gemini
    selected_text: Optional[str]            # Text selected by the user for grammar correction
    polished_result: Optional[List[str]]    # Polished result from Gemini
    selected_polish: Optional[str]          # Polished result selected by the user
    vocab_list : Optional[List[str]]        # List of vocabulary words that is useful from Gemini