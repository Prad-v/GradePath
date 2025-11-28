import axios from 'axios'
import type {
  Board,
  Grade,
  Subject,
  Syllabus,
  ConceptContent,
  RevisionCard,
  Workbook,
  ApiError,
  JobStatus,
  QuestionPaperResponse,
} from '../types'

// For production/Docker: use relative path, nginx will proxy /api to backend
// For development: use full URL with /api prefix
const API_BASE_URL = import.meta.env.VITE_API_URL 
  ? `${import.meta.env.VITE_API_URL}/api`
  : (import.meta.env.PROD ? '/api' : 'http://localhost:8000/api')

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Error handler
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const apiError: ApiError = {
      message: error.response?.data?.detail || error.message || 'An error occurred',
      detail: error.response?.data?.message,
    }
    return Promise.reject(apiError)
  }
)

export const api = {
  // Syllabus endpoints
  async getSyllabus(
    board: Board,
    grade: Grade,
    subject: Subject,
    force_llm: boolean = false
  ): Promise<Syllabus> {
    const response = await apiClient.get('/syllabus', {
      params: { board, grade, subject, force_llm },
    })
    return response.data
  },

  // Content endpoints
  async getConceptContent(
    board: Board,
    grade: Grade,
    subject: Subject,
    chapterId: string,
    conceptId: string,
    force_llm: boolean = false
  ): Promise<ConceptContent> {
    const response = await apiClient.get('/content', {
      params: { board, grade, subject, chapter_id: chapterId, concept_id: conceptId, force_llm },
    })
    return response.data
  },

  // Revision endpoints
  async getRevisionCard(
    board: Board,
    grade: Grade,
    subject: Subject,
    conceptId: string,
    force_llm: boolean = false
  ): Promise<RevisionCard> {
    const response = await apiClient.get('/revision', {
      params: { board, grade, subject, concept_id: conceptId, force_llm },
    })
    return response.data
  },

  // Workbook endpoints
  async getWorkbook(
    board: Board,
    grade: Grade,
    subject: Subject,
    difficulty: 'basic' | 'medium' | 'expert',
    chapterId?: string,
    force_llm: boolean = false
  ): Promise<Workbook> {
    const response = await apiClient.get('/workbook', {
      params: { board, grade, subject, difficulty, chapter_id: chapterId, force_llm },
    })
    return response.data
  },

  // Question paper endpoints
  async getQuestionPapers(
    board: Board,
    grade: Grade,
    subject: Subject,
    force_llm: boolean = false
  ): Promise<QuestionPaperResponse> {
    const response = await apiClient.get('/question-papers', {
      params: { board, grade, subject, force_llm },
    })
    return response.data
  },

  // PDF export
  async downloadPDF(
    board: Board,
    grade: Grade,
    subject: Subject,
    scope: 'course' | 'chapter' | 'concept',
    chapterId?: string,
    conceptId?: string
  ): Promise<Blob> {
    const response = await apiClient.get('/pdf-export', {
      params: {
        board,
        grade,
        subject,
        scope,
        chapter_id: chapterId,
        concept_id: conceptId,
      },
      responseType: 'blob',
    })
    return response.data
  },

  // Job status
  async getJobStatus(jobId: string): Promise<JobStatus> {
    const response = await apiClient.get(`/jobs/${jobId}`)
    return response.data
  },
}

export default api

