from langgraph.types import interrupt

from app.schemas.state import DiaryState


def select_polish_node(state: DiaryState) -> dict:
    """Pause the workflow until the user selects a polished version."""
    polished_result = state.get("polished_result")

    if not isinstance(polished_result, list) or not polished_result:
        raise ValueError("polished_result must be a non-empty list.")

    selected_polish = interrupt(
        {
            "type": "select_polish",
            "message": "Select your preferred polished version.",
            "polished_result": polished_result,
        }
    )

    if not isinstance(selected_polish, str):
        raise ValueError("selected_polish must be a string.")

    selected_polish = selected_polish.strip()

    if not selected_polish:
        raise ValueError("selected_polish must not be empty.")

    if selected_polish not in polished_result:
        raise ValueError("selected_polish must be one of polished_result.")

    return {"selected_polish": selected_polish}
