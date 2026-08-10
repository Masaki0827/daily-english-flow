from typing_extensions import TypedDict


class VocabularyItem(TypedDict):
    word: str
    meaning_ja: str


class DiaryState(TypedDict, total=False):
    original_text: str
    grammar_checked_result: str
    grammar_explanation: str
    polished_result: list[str]
    selected_polish: str
    vocab_list_result: list[VocabularyItem]
