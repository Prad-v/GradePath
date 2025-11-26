import type { ApiError } from '../types'
import './ErrorMessage.css'

interface ErrorMessageProps {
  error: ApiError | string
  onRetry?: () => void
}

export default function ErrorMessage({ error, onRetry }: ErrorMessageProps) {
  const message = typeof error === 'string' ? error : error.message
  const detail = typeof error === 'string' ? undefined : error.detail

  return (
    <div className="error-container">
      <div className="error-message">
        <strong>Error:</strong> {message}
        {detail && <div className="error-detail">{detail}</div>}
      </div>
      {onRetry && (
        <button onClick={onRetry} className="btn btn-secondary">
          Retry
        </button>
      )}
    </div>
  )
}

