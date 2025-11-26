import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Board, Grade, Subject } from '../types'
import './SelectorWizard.css'

const BOARDS: Board[] = ['CBSE', 'ICSE', 'IGCSE', 'Other']
const GRADES: Grade[] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
const SUBJECTS: Subject[] = ['Physics', 'Chemistry', 'Maths', 'Biology', 'English', 'Social Science']

interface SelectorWizardProps {
  onComplete?: (board: Board, grade: Grade, subject: Subject) => void
}

export default function SelectorWizard({ onComplete }: SelectorWizardProps) {
  const [board, setBoard] = useState<Board | ''>('')
  const [grade, setGrade] = useState<Grade | ''>('')
  const [subject, setSubject] = useState<Subject | ''>('')
  const [error, setError] = useState<string>('')
  const navigate = useNavigate()

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!board || !grade || !subject) {
      setError('Please select all fields')
      return
    }

    if (onComplete) {
      onComplete(board as Board, grade as Grade, subject as Subject)
    } else {
      navigate(`/course/${board}/${grade}/${subject}`)
    }
  }

  return (
    <div className="selector-wizard">
      <h2>Select Your Curriculum</h2>
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="board">Board</label>
          <select
            id="board"
            value={board}
            onChange={(e) => {
              setBoard(e.target.value as Board)
              setError('')
            }}
            required
          >
            <option value="">Select Board</option>
            {BOARDS.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="grade">Grade</label>
          <select
            id="grade"
            value={grade}
            onChange={(e) => {
              setGrade(Number(e.target.value) as Grade)
              setError('')
            }}
            required
          >
            <option value="">Select Grade</option>
            {GRADES.map((g) => (
              <option key={g} value={g}>
                Grade {g}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="subject">Subject</label>
          <select
            id="subject"
            value={subject}
            onChange={(e) => {
              setSubject(e.target.value as Subject)
              setError('')
            }}
            required
          >
            <option value="">Select Subject</option>
            {SUBJECTS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>

        {error && <div className="error-message">{error}</div>}

        <button type="submit" className="btn btn-primary">
          Continue
        </button>
      </form>
    </div>
  )
}

