from app.agents.diary_agent import check_grammar
from app.schemas.state import DiaryState

def check_grammar_node(state: DiaryState) -> dict:
    """"
    Node to check the grammar of the original text using Gemini and update the state with the grammar-checked text.
    """
    original_text = state.get("original_text")

    if not isinstance(original_text, str):
        raise ValueError("original_text must be a string.")

    original_text = original_text.strip()

    if not original_text:
        raise ValueError("original_text must not be empty.")

    grammar_checked_result, grammar_explanation = check_grammar(original_text)

    return {
        "grammar_checked_result": grammar_checked_result,
        "grammar_explanation": grammar_explanation,
    }
