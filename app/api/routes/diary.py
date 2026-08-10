import logging

from fastapi import APIRouter, HTTPException, Request
from datetime import datetime
from langgraph.types import Command



from app.agents.diary_agent import GeminiServiceError
from app.api.schemas import (
    DiarySessionCreateRequest,
    DiarySessionCreateResponse,
    PolishSelectionRequest,
    PolishSelectionResponse,
)


logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/", response_model=DiarySessionCreateResponse)
async def create_diary_session(payload: DiarySessionCreateRequest, request: Request):
    """
    Endpoint to create a new diary session.
    Runs the workflow from the submitted text through grammar check and
    polishing, stopping at the polish-selection interrupt.
    """
    session_id = datetime.now().strftime("%Y-%m-%d")
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": session_id}}

    try:
        result = await graph.ainvoke(
            {"original_text": payload.original_text},
            config=config,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except GeminiServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    logger.info(f"Creating diary session with ID: {session_id}")
    return {
        "session_id": session_id,
        "grammar_checked_result": result.get("grammar_checked_result"),
        "grammar_explanation": result.get("grammar_explanation"),
        "polished_result": result.get("polished_result"),
    }

@router.post("/{session_id}/polish-selection", response_model=PolishSelectionResponse)
async def select_polish(
    session_id: str,
    payload: PolishSelectionRequest,
    request: Request,
):
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": session_id}}

    snapshot = await graph.aget_state(config)

    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Session not found.")

    if "select_polish" not in snapshot.next:
        raise HTTPException(
            status_code=409,
            detail="This session is not waiting for a polish selection.",
        )

    try:
        result = await graph.ainvoke(
            Command(resume=payload.selected_polish),
            config=config,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except GeminiServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    # using POlishSelectionResponse model to ensure the response is validated and structured correctly
    return {
        "session_id": session_id,
        "selected_polish": result.get("selected_polish"),
        "vocab_list_result": result.get("vocab_list_result"),
    }

