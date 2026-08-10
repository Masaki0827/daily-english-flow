import "./PolishSelectionScreen.css"

type PolishSelectionScreenProps = {
    grammarCheckedResult: string
    grammarExplanation: string
    polishedResult: string[]
    onSelect: (selected_polish: string) => void
    isLoading: boolean
    error: string | null
}

export function PolishSelectionScreen({
    grammarCheckedResult,
    grammarExplanation,
    polishedResult,
    onSelect,
    isLoading,
    error,
}: PolishSelectionScreenProps) {
    return (
        <div className="polish-selection">
            <h2>Grammar-checked text</h2>
            <p className="grammar-checked">{grammarCheckedResult}</p>
            <p className="grammar-explanation">{grammarExplanation}</p>

            <h2>Choose your favorite phrasing</h2>
            <ul>
                {polishedResult.map((candidate) => (
                    <li key={candidate}>
                        <button
                            type="button"
                            onClick={() => onSelect(candidate)}
                            disabled={isLoading}
                        >
                            {candidate}
                        </button>
                    </li>
                ))}
            </ul>

            {error && <p role="alert">{error}</p>}
        </div>
    )
}
