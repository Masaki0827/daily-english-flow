from app.agents.diary_agent import make_vocab_list
from app.schemas.state import DiaryState

def make_vocab_list_node(state: DiaryState) -> dict:
    """
    Generate a vocabulary list from the polished version selected by the user.
    """
    selected_polish = state.get("selected_polish")

    if not isinstance(selected_polish, str):
        raise ValueError("selected_polish must be a string.")

    selected_polish = selected_polish.strip()

    if not selected_polish:
        raise ValueError("selected_polish must not be empty.")

    vocab_list_result = make_vocab_list(selected_polish)

    return {
        "vocab_list_result": vocab_list_result,
    }
