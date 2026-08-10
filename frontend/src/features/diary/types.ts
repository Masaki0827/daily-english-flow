import type { VocabularyItem } from "../../types/schemas"

export type DiaryFlowState =
  | { step: "input" }
  | {
    step: "reviewing"
    session_id: string
    grammar_checked_result: string
    grammar_explanation: string
    polished_result: string[]
  }
  | {
    step: "final_result"
    session_id: string
    selected_polish: string
    vocab_list_result: VocabularyItem[]
  }