export type Board = 'CBSE' | 'ICSE' | 'IGCSE' | 'Other'
export type Grade = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12
export type Subject = 'Physics' | 'Chemistry' | 'Maths' | 'Biology' | 'English' | 'Social Science'

export interface Chapter {
  id: string
  name: string
  order: number
  concepts: Concept[]
}

export interface Concept {
  id: string
  title: string
  brief_description: string
}

export interface Syllabus {
  board: Board
  grade: Grade
  subject: Subject
  chapters: Chapter[]
}

export interface ConceptContent {
  concept_id: string
  explanation: string
  examples: Example[]
  real_life_uses: string[]
  worksheets: WorksheetQuestion[]
  revision_card: RevisionCard
  estimated_time: number
}

export interface Example {
  problem: string
  solution: string[]
  explanation: string
}

export interface WorksheetQuestion {
  id: string
  text: string
  difficulty: 'basic' | 'medium' | 'advanced'
  type: 'MCQ' | 'short_answer' | 'numerical' | 'reasoning'
  expected_time: number
  answer_hint?: string
}

export interface RevisionCard {
  key_ideas: string[]
  fast_methods: string[]
  common_mistakes: string[]
}

export interface Workbook {
  id: string
  board: Board
  grade: Grade
  subject: Subject
  difficulty_level: 'basic' | 'medium' | 'expert'
  chapters: string[]
  questions: WorkbookQuestion[]
}

export interface WorkbookQuestion {
  id: string
  concept_id: string
  chapter_id: string
  text: string
  difficulty: 'basic' | 'medium' | 'expert'
  expected_time: number
}

export interface ApiError {
  message: string
  detail?: string
}

export interface JobStatus {
  job_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  message?: string
}

export interface QuestionPaper {
  year: number
  title: string
  download_url: string
  source?: string
  snippet?: string
}

export interface QuestionPaperResponse {
  board: Board
  grade: Grade
  subject: Subject
  papers: QuestionPaper[]
}

