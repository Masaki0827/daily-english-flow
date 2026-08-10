from app.agents.diary_agent import polish_text
from app.schemas.state import DiaryState

def polish_text_node(state: DiaryState) -> dict:
    """
    Generate polished versions of the entire grammar-checked diary.
    """
    original_text = state.get("original_text")
    grammar_checked_result = state.get("grammar_checked_result")

    if not isinstance(original_text, str) or not original_text.strip():
        raise ValueError("original_text must be a non-empty string.")

    if (
        not isinstance(grammar_checked_result, str)
        or not grammar_checked_result.strip()
    ):
        raise ValueError(
            "grammar_checked_result must be a non-empty string."
        )

    polished_result = polish_text(
        original_text=original_text.strip(),
        grammar_checked_text=grammar_checked_result.strip(),
    )

    return {
        "polished_result": polished_result,
    }
