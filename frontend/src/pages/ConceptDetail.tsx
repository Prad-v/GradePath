import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { api } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import type { ConceptContent, ApiError, QuestionPaper } from '../types'
import './ConceptDetail.css'

export default function ConceptDetail() {
  const { board, grade, subject, chapter, concept } = useParams<{
    board: string
    grade: string
    subject: string
    chapter: string
    concept: string
  }>()

  const [content, setContent] = useState<ConceptContent | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<ApiError | null>(null)
  const [refreshing, setRefreshing] = useState(false)
  const [questionPapers, setQuestionPapers] = useState<QuestionPaper[]>([])
  const [papersLoading, setPapersLoading] = useState(false)
  const [papersError, setPapersError] = useState<ApiError | null>(null)

  const fetchContent = async (force_llm: boolean = false) => {
    if (!board || !grade || !subject || !chapter || !concept) return

    try {
      if (force_llm) {
        setRefreshing(true)
      } else {
        setLoading(true)
      }
      setError(null)
      const data = await api.getConceptContent(
        board as any,
        Number(grade) as any,
        subject as any,
        chapter,
        concept,
        force_llm
      )
      setContent(data)
    } catch (err) {
      setError(err as ApiError)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => {
    if (!board || !grade || !subject || !chapter || !concept) {
      setError({ message: 'Invalid parameters' })
      setLoading(false)
      return
    }

    fetchContent(false)
  }, [board, grade, subject, chapter, concept])

  const handleDownloadPDF = async () => {
    if (!board || !grade || !subject || !chapter || !concept) return

    try {
      const blob = await api.downloadPDF(
        board as any,
        Number(grade) as any,
        subject as any,
        'concept',
        chapter,
        concept
      )
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${board}_Grade${grade}_${subject}_Concept.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      console.error('Failed to download PDF:', err)
    }
  }

  const handleFetchQuestionPapers = async () => {
    if (!board || !grade || !subject) return

    try {
      setPapersLoading(true)
      setPapersError(null)
      const data = await api.getQuestionPapers(
        board as any,
        Number(grade) as any,
        subject as any
      )
      setQuestionPapers(data.papers)
    } catch (err) {
      setPapersError(err as ApiError)
    } finally {
      setPapersLoading(false)
    }
  }

  if (loading) {
    return <LoadingSpinner message="Loading concept content..." />
  }

  if (error) {
    return (
      <ErrorMessage
        error={error}
        onRetry={() => window.location.reload()}
      />
    )
  }

  if (!content) {
    return <ErrorMessage error={{ message: 'No content available' }} />
  }

  return (
    <div className="concept-detail">
      <header className="concept-header">
        <Link
          to={`/course/${board}/${grade}/${subject}`}
          className="back-link"
        >
          ← Back to Course
        </Link>
        <div className="header-actions">
          <button
            onClick={() => fetchContent(true)}
            className="btn btn-secondary"
            disabled={refreshing}
          >
            {refreshing ? 'Refreshing...' : 'Force Refresh from LLM'}
          </button>
          <button onClick={handleDownloadPDF} className="btn btn-primary">
            Download PDF
          </button>
        </div>
      </header>

      <main className="concept-content">
        <section className="content-section">
          <h2>Detailed Explanation</h2>
          <div className="explanation-text">{content.explanation}</div>
        </section>

        {content.examples.length > 0 && (
          <section className="content-section">
            <h2>Worked Examples</h2>
            {content.examples.map((example, idx) => (
              <div key={idx} className="example-card">
                <h3>Example {idx + 1}</h3>
                <div className="problem">
                  <strong>Problem:</strong> {example.problem}
                </div>
                <div className="solution">
                  <strong>Solution:</strong>
                  <ol>
                    {example.solution.map((step, stepIdx) => (
                      <li key={stepIdx}>{step}</li>
                    ))}
                  </ol>
                </div>
                {example.explanation && (
                  <div className="explanation">
                    <strong>Explanation:</strong> {example.explanation}
                  </div>
                )}
              </div>
            ))}
          </section>
        )}

        {content.real_life_uses.length > 0 && (
          <section className="content-section">
            <h2>Real-Life Applications</h2>
            <ul className="real-life-list">
              {content.real_life_uses.map((use, idx) => (
                <li key={idx}>{use}</li>
              ))}
            </ul>
          </section>
        )}

        {content.worksheets.length > 0 && (
          <section className="content-section">
            <h2>Practice Questions ({content.worksheets.length})</h2>
            <div className="worksheets-list">
              {content.worksheets.map((question) => (
                <div key={question.id} className="question-card">
                  <div className="question-header">
                    <span className="question-type">{question.type}</span>
                    <span className={`difficulty-badge ${question.difficulty}`}>
                      {question.difficulty}
                    </span>
                  </div>
                  <p className="question-text">{question.text}</p>
                  {question.answer_hint && (
                    <details className="hint">
                      <summary>Hint</summary>
                      <p>{question.answer_hint}</p>
                    </details>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {content.revision_card && (
          <section className="content-section">
            <h2>Quick Revision & Tricks</h2>
            <div className="revision-card">
              <div className="revision-section">
                <h3>Key Ideas</h3>
                <ul>
                  {content.revision_card.key_ideas.map((idea, idx) => (
                    <li key={idx}>{idea}</li>
                  ))}
                </ul>
              </div>
              <div className="revision-section">
                <h3>Fast Methods</h3>
                <ul>
                  {content.revision_card.fast_methods.map((method, idx) => (
                    <li key={idx}>{method}</li>
                  ))}
                </ul>
              </div>
              <div className="revision-section">
                <h3>Common Mistakes & Traps</h3>
                <ul>
                  {content.revision_card.common_mistakes.map((mistake, idx) => (
                    <li key={idx}>{mistake}</li>
                  ))}
                </ul>
              </div>
            </div>
          </section>
        )}

        <section className="content-section">
          <div className="question-papers-header">
            <h2>Previous Question Papers</h2>
            <button
              className="btn btn-secondary"
              onClick={handleFetchQuestionPapers}
              disabled={papersLoading || !board || !grade || !subject}
            >
              {papersLoading
                ? 'Loading...'
                : questionPapers.length > 0
                ? 'Refresh'
                : 'Load Papers'}
            </button>
          </div>
          {papersError && (
            <div className="inline-error">{papersError.message}</div>
          )}
          {questionPapers.length > 0 && (
            <ul className="question-papers-list">
              {questionPapers.map((paper) => (
                <li key={paper.year} className="question-paper-card">
                  <div className="question-paper-meta">
                    <div>
                      <h3>{paper.title}</h3>
                      <p>Year {paper.year}</p>
                    </div>
                    <a
                      href={paper.download_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="paper-download-link"
                    >
                      Download
                    </a>
                  </div>
                  {paper.snippet && <p>{paper.snippet}</p>}
                  {paper.source && (
                    <small>Source: {paper.source.replace('http://', '').replace('https://', '')}</small>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
    </div>
  )
}

