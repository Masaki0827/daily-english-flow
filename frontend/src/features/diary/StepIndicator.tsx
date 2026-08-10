import "./StepIndicator.css"

type StepIndicatorProps = {
    currentStep: number
    labels: string[]
}

export function StepIndicator({ currentStep, labels }: StepIndicatorProps) {
    return (
        <ol className="step-indicator">
            {labels.map((label, index) => {
                const stepNumber = index + 1
                const status =
                    stepNumber < currentStep ? "done" : stepNumber === currentStep ? "current" : "upcoming"

                return (
                    <li key={label} className={`step step-${status}`}>
                        <span className="step-number">{stepNumber}</span>
                        <span className="step-label">{label}</span>
                    </li>
                )
            })}
        </ol>
    )
}
