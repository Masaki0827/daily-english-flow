import { DiaryFlow } from "./features/diary/DiaryFlow"
import "./App.css"

export default function App() {
  return (
    <>
      <header className="app-header">
        <h1>Daily English Flow</h1>
        <p className="app-subtitle">Turn today into an English diary entry.</p>
      </header>
      <DiaryFlow />
    </>
  )
}
