import { useState, type SubmitEvent } from "react"
import "./InputForm.css"

type InputFormProps = {
    onSubmit: (original_text: string) => void
    isLoading: boolean
    error: string | null
}

export function InputForm({ onSubmit, isLoading, error }: InputFormProps) {
    const [text, setText] = useState("")

    function handleSubmit(e: SubmitEvent<HTMLFormElement>) {
        e.preventDefault()  // stop sending the form to the server and reloading the page
        if (!text.trim()) {
            return
        }
        onSubmit(text)
    }

    return (
        <form className="input-form" onSubmit={handleSubmit}>
            <label htmlFor="original_text">Please write today's English diary!</label>
            <textarea
                id="original_text"
                value={text}
                onChange={(e) => setText(e.target.value)}
                disabled={isLoading}
                rows={10}
            />

            {error && <p role="alert">{error}</p>}

            <button type="submit" className="btn-primary" disabled={isLoading || !text.trim()}>
                {isLoading ? "Submitting..." : "Check my grammar"}
            </button>
        </form>
    )
}
