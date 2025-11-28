import { useState } from 'react'
import { Link } from 'react-router-dom'
import SelectorWizard from '../components/SelectorWizard'
import type { Board, Grade, Subject } from '../types'
import './Home.css'

export default function Home() {
  const [selected, setSelected] = useState<{
    board: Board
    grade: Grade
    subject: Subject
  } | null>(null)

  const handleComplete = (board: Board, grade: Grade, subject: Subject) => {
    setSelected({ board, grade, subject })
  }

  return (
    <div className="home-page">
      <header className="home-header">
        <div className="header-content">
          <div>
            <h1>GradePath</h1>
            <p className="subtitle">Multi-Agentic Educational Learning Platform</p>
          </div>
          <Link to="/settings" className="settings-link">
            Settings
          </Link>
        </div>
      </header>

      <main className="home-main">
        {!selected ? (
          <SelectorWizard onComplete={handleComplete} />
        ) : (
          <div className="selection-summary">
            <h2>Selected Curriculum</h2>
            <div className="summary-card">
              <p><strong>Board:</strong> {selected.board}</p>
              <p><strong>Grade:</strong> {selected.grade}</p>
              <p><strong>Subject:</strong> {selected.subject}</p>
            </div>
            <button
              className="btn btn-primary"
              onClick={() => {
                window.location.href = `/course/${selected.board}/${selected.grade}/${selected.subject}`
              }}
            >
              View Course
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => setSelected(null)}
              style={{ marginLeft: '1rem' }}
            >
              Change Selection
            </button>
          </div>
        )}
      </main>
    </div>
  )
}

