import { useEffect, useState } from 'react'
import { settingsApi, type PriorityLinkRequest } from '../services/settings_api'
import type {
  AllPriorityLinksResponse,
  PriorityLinkResponse,
  AgentType,
  Board,
  Grade,
  Subject,
} from '../types'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import './Settings.css'

const AGENT_LABELS: Record<AgentType, string> = {
  syllabus: 'Syllabus Agent',
  question_papers: 'Question Papers Agent',
  content: 'Content Agent',
  revision: 'Revision Agent',
  workbook: 'Workbook Agent',
}

const BOARDS: Board[] = ['CBSE', 'ICSE', 'IGCSE', 'Other']
const GRADES: Grade[] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
const SUBJECTS: Subject[] = ['Physics', 'Chemistry', 'Maths', 'Biology', 'English', 'Social Science']

export default function Settings() {
  const [linksData, setLinksData] = useState<AllPriorityLinksResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editingLink, setEditingLink] = useState<number | null>(null)
  const [showAddForm, setShowAddForm] = useState(false)
  const [newLink, setNewLink] = useState<PriorityLinkRequest>({
    agent_type: 'syllabus',
    board: null,
    grade: null,
    subject: null,
    url: '',
    priority_order: 0,
  })

  useEffect(() => {
    loadPriorityLinks()
  }, [])

  const loadPriorityLinks = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await settingsApi.getAllPriorityLinks()
      setLinksData(data)
    } catch (err: any) {
      setError(err.message || 'Failed to load priority links')
    } finally {
      setLoading(false)
    }
  }

  const handleAddLink = async () => {
    if (!newLink.url.trim()) {
      setError('URL is required')
      return
    }

    try {
      if (!newLink.url.startsWith('http://') && !newLink.url.startsWith('https://')) {
        setError('URL must start with http:// or https://')
        return
      }

      await settingsApi.createPriorityLink(newLink)
      setNewLink({
        agent_type: 'syllabus',
        board: null,
        grade: null,
        subject: null,
        url: '',
        priority_order: 0,
      })
      setShowAddForm(false)
      await loadPriorityLinks()
    } catch (err: any) {
      setError(err.message || 'Failed to add priority link')
    }
  }

  const handleUpdateLink = async (linkId: number, link: PriorityLinkRequest) => {
    try {
      if (!link.url.startsWith('http://') && !link.url.startsWith('https://')) {
        setError('URL must start with http:// or https://')
        return
      }

      await settingsApi.updatePriorityLink(linkId, link)
      setEditingLink(null)
      await loadPriorityLinks()
    } catch (err: any) {
      setError(err.message || 'Failed to update priority link')
    }
  }

  const handleDeleteLink = async (linkId: number) => {
    if (!confirm('Are you sure you want to delete this priority link?')) {
      return
    }

    try {
      await settingsApi.deletePriorityLink(linkId)
      await loadPriorityLinks()
    } catch (err: any) {
      setError(err.message || 'Failed to delete priority link')
    }
  }

  if (loading) {
    return <LoadingSpinner message="Loading settings..." />
  }

  if (error && !linksData) {
    return <ErrorMessage error={{ message: error }} onRetry={loadPriorityLinks} />
  }

  return (
    <div className="settings-page">
      <header className="settings-header">
        <h1>Settings</h1>
        <p className="settings-description">
          Configure priority links for each agent. These links will be parsed and used as
          high-priority sources in web search.
        </p>
      </header>

      {error && (
        <div className="error-banner" onClick={() => setError(null)}>
          {error} (Click to dismiss)
        </div>
      )}

      <div className="settings-content">
        {/* Add Link Form - Always visible at top */}
        {showAddForm ? (
          <div className="add-link-section">
            <h2>Add New Priority Link</h2>
            <div className="add-link-form">
              <div className="form-row">
                <div className="form-group">
                  <label>Agent Type *</label>
                  <select
                    value={newLink.agent_type}
                    onChange={(e) =>
                      setNewLink({ ...newLink, agent_type: e.target.value as AgentType })
                    }
                    className="form-select"
                  >
                    {Object.entries(AGENT_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label>Board (optional - leave empty for global)</label>
                  <select
                    value={newLink.board || ''}
                    onChange={(e) =>
                      setNewLink({ ...newLink, board: e.target.value || null })
                    }
                    className="form-select"
                  >
                    <option value="">Global (All Boards)</option>
                    {BOARDS.map((board) => (
                      <option key={board} value={board}>
                        {board}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label>Grade (optional)</label>
                  <select
                    value={newLink.grade || ''}
                    onChange={(e) =>
                      setNewLink({
                        ...newLink,
                        grade: e.target.value ? parseInt(e.target.value) : null,
                      })
                    }
                    className="form-select"
                  >
                    <option value="">All Grades</option>
                    {GRADES.map((grade) => (
                      <option key={grade} value={grade}>
                        Grade {grade}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label>Subject (optional)</label>
                  <select
                    value={newLink.subject || ''}
                    onChange={(e) =>
                      setNewLink({ ...newLink, subject: e.target.value || null })
                    }
                    className="form-select"
                  >
                    <option value="">All Subjects</option>
                    {SUBJECTS.map((subject) => (
                      <option key={subject} value={subject}>
                        {subject}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="form-row">
                <div className="form-group full-width">
                  <label>URL *</label>
                  <input
                    type="url"
                    placeholder="Enter URL (http:// or https://)"
                    value={newLink.url}
                    onChange={(e) => setNewLink({ ...newLink, url: e.target.value })}
                    className="form-input"
                  />
                </div>
                <div className="form-group">
                  <label>Priority Order</label>
                  <input
                    type="number"
                    placeholder="0 (lower = higher priority)"
                    value={newLink.priority_order || 0}
                    onChange={(e) =>
                      setNewLink({
                        ...newLink,
                        priority_order: parseInt(e.target.value) || 0,
                      })
                    }
                    className="form-input"
                    min="0"
                  />
                </div>
              </div>
              <div className="form-actions">
                <button className="btn btn-primary" onClick={handleAddLink}>
                  Add Link
                </button>
                <button
                  className="btn btn-secondary"
                  onClick={() => {
                    setShowAddForm(false)
                    setNewLink({
                      agent_type: 'syllabus',
                      board: null,
                      grade: null,
                      subject: null,
                      url: '',
                      priority_order: 0,
                    })
                  }}
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="add-link-section">
            <button
              className="btn btn-primary add-link-btn-large"
              onClick={() => setShowAddForm(true)}
            >
              + Add New Priority Link
            </button>
          </div>
        )}

        {/* Existing Links by Agent */}
        {linksData?.links_by_agent.map((agentGroup) => (
          <div key={agentGroup.agent_type} className="agent-section">
            <h2>{AGENT_LABELS[agentGroup.agent_type]}</h2>
            <div className="links-list">
              {agentGroup.links.map((link) => (
                <div key={link.id} className="link-item">
                  {editingLink === link.id ? (
                    <EditLinkForm
                      link={link}
                      onSave={(updatedLink) => handleUpdateLink(link.id, updatedLink)}
                      onCancel={() => setEditingLink(null)}
                    />
                  ) : (
                    <>
                      <div className="link-info">
                        <div className="link-scope">
                          {link.board && link.grade && link.subject ? (
                            <span className="scope-badge">
                              {link.board} Grade {link.grade} {link.subject}
                            </span>
                          ) : (
                            <span className="scope-badge global">Global</span>
                          )}
                        </div>
                        <span className="link-url">{link.url}</span>
                        <span className="link-priority">Priority: {link.priority_order}</span>
                      </div>
                      <div className="link-actions">
                        <button
                          className="btn btn-secondary"
                          onClick={() => setEditingLink(link.id)}
                        >
                          Edit
                        </button>
                        <button
                          className="btn btn-danger"
                          onClick={() => handleDeleteLink(link.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </>
                  )}
                </div>
              ))}
              {agentGroup.links.length === 0 && (
                <div className="empty-agent-state">
                  <p>No priority links configured for this agent.</p>
                </div>
              )}
            </div>
          </div>
        ))}

        {(!linksData || linksData.links_by_agent.length === 0) && !showAddForm && (
          <div className="empty-state">
            <p>No priority links configured yet. Click "Add New Priority Link" above to get started.</p>
          </div>
        )}
      </div>
    </div>
  )
}

interface EditLinkFormProps {
  link: PriorityLinkResponse
  onSave: (link: PriorityLinkRequest) => void
  onCancel: () => void
}

function EditLinkForm({ link, onSave, onCancel }: EditLinkFormProps) {
  const [agentType, setAgentType] = useState<AgentType>(link.agent_type)
  const [board, setBoard] = useState<string | null>(link.board || null)
  const [grade, setGrade] = useState<number | null>(link.grade || null)
  const [subject, setSubject] = useState<string | null>(link.subject || null)
  const [url, setUrl] = useState(link.url)
  const [priorityOrder, setPriorityOrder] = useState(link.priority_order)

  const handleSave = () => {
    onSave({
      agent_type: agentType,
      board: board || null,
      grade: grade || null,
      subject: subject || null,
      url,
      priority_order: priorityOrder,
    })
  }

  return (
    <div className="edit-link-form-full">
      <div className="form-row">
        <div className="form-group">
          <label>Agent Type</label>
          <select
            value={agentType}
            onChange={(e) => setAgentType(e.target.value as AgentType)}
            className="form-select"
          >
            {Object.entries(AGENT_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label>Board</label>
          <select
            value={board || ''}
            onChange={(e) => setBoard(e.target.value || null)}
            className="form-select"
          >
            <option value="">Global</option>
            {BOARDS.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label>Grade</label>
          <select
            value={grade || ''}
            onChange={(e) => setGrade(e.target.value ? parseInt(e.target.value) : null)}
            className="form-select"
          >
            <option value="">All</option>
            {GRADES.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label>Subject</label>
          <select
            value={subject || ''}
            onChange={(e) => setSubject(e.target.value || null)}
            className="form-select"
          >
            <option value="">All</option>
            {SUBJECTS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className="form-row">
        <div className="form-group full-width">
          <label>URL</label>
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="form-input"
          />
        </div>
        <div className="form-group">
          <label>Priority Order</label>
          <input
            type="number"
            value={priorityOrder}
            onChange={(e) => setPriorityOrder(parseInt(e.target.value) || 0)}
            className="form-input"
            min="0"
          />
        </div>
      </div>
      <div className="form-actions">
        <button className="btn btn-primary" onClick={handleSave}>
          Save
        </button>
        <button className="btn btn-secondary" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </div>
  )
}

