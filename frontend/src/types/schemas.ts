
export type VocabularyItem = {
    word: string
    meaning_ja: string
}

// front → backend
export type DiarySessionCreateRequest = {
    original_text: string
}
// backend → front
export type DiarySessionCreateResponse = {
    session_id: string
    grammar_checked_result: string
    grammar_explanation: string
    polished_result: string[]   // list of strings
}

// front → backend
export type PolishSelectionRequest = {
    selected_polish: string
}

// backend → front
export type PolishSelectionResponse = {
    session_id: string
    selected_polish: string
    vocab_list_result: VocabularyItem[]  // list of VocabularyItem 
}

export type ApiErrorResponse = {
    detail: string
}

