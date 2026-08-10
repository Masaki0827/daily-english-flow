import type { VocabularyItem } from "../../types/schemas"
import "./ResultScreen.css"

type ResultScreenProps = {
    selectedPolish: string
    vocabListResult: VocabularyItem[]
    onRestart: () => void
}

export function ResultScreen({ selectedPolish, vocabListResult, onRestart }: ResultScreenProps) {
    return (
        <div className="result-screen">
            <h2>Your final text</h2>
            <p className="selected-polish">{selectedPolish}</p>

            <h2>Vocabulary to remember</h2>
            <ul>
                {vocabListResult.map((item) => (
                    <li key={item.word}>
                        <strong>{item.word}</strong>: {item.meaning_ja}
                    </li>
                ))}
            </ul>

            <button type="button" className="btn-primary" onClick={onRestart}>
                Start over
            </button>
        </div>
    )
}
