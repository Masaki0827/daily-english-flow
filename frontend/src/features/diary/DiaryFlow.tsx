import { useDiaryFlow } from "./useDiaryFlow";
import { InputForm } from "./InputForm";
import { PolishSelectionScreen } from "./PolishSelectionScreen";
import { ResultScreen } from "./ResultScreen";
import { StepIndicator } from "./StepIndicator";
import type { DiaryFlowState } from "./types";
import "./DiaryFlow.css";

const STEP_LABELS = ["Write", "Choose a phrasing", "Review"];

function stepNumberFor(step: DiaryFlowState["step"]) {
    switch (step) {
        case "input":
            return 1;
        case "reviewing":
            return 2;
        case "final_result":
            return 3;
    }
}

export function DiaryFlow() {
    const { state, isLoading, error, submitDiary, submitPolishSelection, reset } = useDiaryFlow();

    return (
        <div className="diary-flow">
            <StepIndicator currentStep={stepNumberFor(state.step)} labels={STEP_LABELS} />

            <div className="diary-flow-card">
                {(() => {
                    switch (state.step) {
                        case "input":
                            return <InputForm onSubmit={submitDiary} isLoading={isLoading} error={error} />;
                        case "reviewing":
                            return (
                                <PolishSelectionScreen
                                    grammarCheckedResult={state.grammar_checked_result}
                                    grammarExplanation={state.grammar_explanation}
                                    polishedResult={state.polished_result}
                                    onSelect={submitPolishSelection}
                                    isLoading={isLoading}
                                    error={error}
                                />
                            );
                        case "final_result":
                            return (
                                <ResultScreen
                                    selectedPolish={state.selected_polish}
                                    vocabListResult={state.vocab_list_result}
                                    onRestart={reset}
                                />
                            );
                    }
                })()}
            </div>
        </div>
    );
}
