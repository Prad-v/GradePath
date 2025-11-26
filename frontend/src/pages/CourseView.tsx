import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import type { Syllabus, ApiError } from '../types'
import './CourseView.css'

export default function CourseView() {
  const { board, grade, subject } = useParams<{
    board: string
    grade: string
    subject: string
  }>()

  const [syllabus, setSyllabus] = useState<Syllabus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<ApiError | null>(null)

  useEffect(() => {
    if (!board || !grade || !subject) {
      setError({ message: 'Invalid parameters' })
      setLoading(false)
      return
    }

    const fetchSyllabus = async () => {
      try {
        setLoading(true)
        setError(null)
        const data = await api.getSyllabus(
          board as any,
          Number(grade) as any,
          subject as any
        )
        setSyllabus(data)
      } catch (err) {
        setError(err as ApiError)
      } finally {
        setLoading(false)
      }
    }

    fetchSyllabus()
  }, [board, grade, subject])

  const handleDownloadPDF = async () => {
    if (!board || !grade || !subject) return

    try {
      const blob = await api.downloadPDF(
        board as any,
        Number(grade) as any,
        subject as any,
        'course'
      )
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${board}_Grade${grade}_${subject}_Course.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      console.error('Failed to download PDF:', err)
    }
  }

  if (loading) {
    return <LoadingSpinner message="Loading course syllabus..." />
  }

  if (error) {
    return (
      <ErrorMessage
        error={error}
        onRetry={() => window.location.reload()}
      />
    )
  }

  if (!syllabus) {
    return <ErrorMessage error={{ message: 'No syllabus data available' }} />
  }

  return (
    <div className="course-view">
      <header className="course-header">
        <Link to="/" className="back-link">← Back to Home</Link>
        <h1>
          {syllabus.board} - Grade {syllabus.grade} - {syllabus.subject}
        </h1>
        <button onClick={handleDownloadPDF} className="btn btn-primary">
          Download PDF
        </button>
      </header>

      <main className="course-content">
        <div className="chapters-list">
          <h2>Chapters</h2>
          {syllabus.chapters.map((chapter) => (
            <div key={chapter.id} className="chapter-card">
              <h3>
                Chapter {chapter.order}: {chapter.name}
              </h3>
              <div className="concepts-list">
                {chapter.concepts.map((concept) => (
                  <Link
                    key={concept.id}
                    to={`/concept/${board}/${grade}/${subject}/${chapter.id}/${concept.id}`}
                    className="concept-link"
                  >
                    <div className="concept-item">
                      <h4>{concept.title}</h4>
                      <p>{concept.brief_description}</p>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}

