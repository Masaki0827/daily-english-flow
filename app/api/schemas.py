from pydantic import BaseModel, Field

from app.schemas.state import VocabularyItem


class DiarySessionCreateRequest(BaseModel):
    original_text: str = Field(min_length=1)


class DiarySessionCreateResponse(BaseModel):
    session_id: str
    grammar_checked_result: str
    grammar_explanation: str
    polished_result: list[str]


class PolishSelectionRequest(BaseModel):
    selected_polish: str


class PolishSelectionResponse(BaseModel):
    session_id: str
    selected_polish: str
    vocab_list_result: list[VocabularyItem]