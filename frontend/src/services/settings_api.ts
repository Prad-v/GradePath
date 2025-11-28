import axios from 'axios'
import type { PriorityLinkResponse, AllPriorityLinksResponse } from '../types'

const API_BASE_URL = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/api`
  : (import.meta.env.PROD ? '/api' : 'http://localhost:8000/api')

const settingsClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export interface PriorityLinkRequest {
  agent_type: 'syllabus' | 'question_papers' | 'content' | 'revision' | 'workbook'
  board?: string | null
  grade?: number | null
  subject?: string | null
  url: string
  priority_order?: number
}

export const settingsApi = {
  async getAllPriorityLinks(): Promise<AllPriorityLinksResponse> {
    const response = await settingsClient.get('/settings/priority-links')
    return response.data
  },

  async createPriorityLink(link: PriorityLinkRequest): Promise<PriorityLinkResponse> {
    const response = await settingsClient.post('/settings/priority-links', link)
    return response.data
  },

  async updatePriorityLink(
    linkId: number,
    link: PriorityLinkRequest
  ): Promise<PriorityLinkResponse> {
    const response = await settingsClient.put(`/settings/priority-links/${linkId}`, link)
    return response.data
  },

  async deletePriorityLink(linkId: number): Promise<void> {
    await settingsClient.delete(`/settings/priority-links/${linkId}`)
  },
}

export default settingsApi

