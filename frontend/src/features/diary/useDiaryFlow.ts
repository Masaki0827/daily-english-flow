import { useState } from "react";
import { ApiError, createDiarySession, selectPolish } from "../../lib/api/diary";
import type {DiaryFlowState } from "./types"

export function useDiaryFlow() {
  // contst[variable of data, function to update the data] = useState<type of data>(initial value of data)
  const [state, setState] = useState<DiaryFlowState>({ step: "input" });    // useState is a React hook 
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submitDiary(original_text: string) {
    setIsLoading(true);
    setError(null);
    try {
      const result = await createDiarySession(original_text);
      setState({
        step: "reviewing",
        session_id: result.session_id,
        grammar_checked_result: result.grammar_checked_result,
        grammar_explanation: result.grammar_explanation,
        polished_result: result.polished_result,
      });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unknown error occurred.");
    } finally {
      setIsLoading(false);
    }
  }
  async function submitPolishSelection(selected_polish: string) {
    if (state.step !== "reviewing") {
      return; // if not in the reviewing step, do nothing
    }
    setIsLoading(true);
    setError(null);
    try {
        const result = await selectPolish(state.session_id, selected_polish);
        setState({
        step: "final_result",
        session_id: result.session_id,
        selected_polish: result.selected_polish,
        vocab_list_result: result.vocab_list_result,
        });
    } catch (e) {
        setError(e instanceof ApiError ? e.message : "Unknown error occurred.");    // Update null to this error
    } finally {
        setIsLoading(false);
    }
  }

  function reset() {
    setState({ step: "input" });
    setError(null);
  }

  return { state, isLoading, error, submitDiary, submitPolishSelection, reset };
}