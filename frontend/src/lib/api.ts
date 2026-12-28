import axios from 'axios'

/**
 * EduPilot API client.
 *
 * Backend: FastAPI, router mounted at /api/v1 (backend/app/api/v1/router.py).
 * Set VITE_API_URL at build time to the deployed backend origin + /api/v1,
 * e.g. VITE_API_URL=https://edupilot-api.onrender.com/api/v1
 * Falls back to the local backend for development.
 *
 * Auth: the backend currently runs with authentication disabled and a shared
 * guest user (backend/app/core/deps.py), so no token header is sent. If a
 * token is ever stored in localStorage under `edupilot_token`, it is attached
 * automatically.
 */
const isLocalHost =
  typeof window !== 'undefined' &&
  ['localhost', '127.0.0.1'].includes(window.location.hostname)

const baseURL =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ||
  // A production build without VITE_API_URL must not silently call the
  // visitor's own localhost; fall back to the deployed free-tier backend.
  (isLocalHost
    ? 'http://localhost:8000/api/v1'
    : 'https://edupilot-api-465c.onrender.com/api/v1')

export const api = axios.create({
  baseURL,
  // Agent/chat runs can take a while (multi-agent orchestration + LLM calls).
  timeout: 180_000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('edupilot_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export type ProfileType = 'undergraduate' | 'postgraduate'

// ── Universities & scholarships ─────────────────────────────────────────────
// backend/app/api/v1/universities.py — prefix /universities
export const universityApi = {
  // GET /universities?country=&search=&max_tuition=&institution_type=&live=&limit=
  list: (params?: {
    country?: string
    search?: string
    max_tuition?: number | string
    institution_type?: string
    live?: boolean
    limit?: number
  }) => api.get('/universities', { params }),

  // GET /universities/{university_id}
  get: (id: string) => api.get(`/universities/${id}`),

  // GET /universities/scholarships/list?limit=
  scholarships: (params?: { limit?: number }) =>
    api.get('/universities/scholarships/list', { params }),

  // GET /universities/countries/list
  countries: () => api.get('/universities/countries/list'),

  // POST /universities/live-tuition  { university_name, course_name, country? }
  fetchLiveTuition: (payload: {
    university_name: string
    course_name: string
    country?: string
  }) => api.post('/universities/live-tuition', payload),
}

// ── Student profile ─────────────────────────────────────────────────────────
// backend/app/api/v1/profile.py — prefix /profile
export const profileApi = {
  // GET /profile?profile_type=undergraduate|postgraduate
  get: (profileType: ProfileType = 'undergraduate') =>
    api.get('/profile', { params: { profile_type: profileType } }),

  // POST /profile  (ProfileCreateRequest)
  create: (payload: Record<string, unknown>) => api.post('/profile', payload),

  // PUT /profile  (ProfileUpdateRequest)
  update: (payload: Record<string, unknown>) => api.put('/profile', payload),

  // DELETE /profile?profile_type=
  delete: (profileType: ProfileType = 'undergraduate') =>
    api.delete('/profile', { params: { profile_type: profileType } }),

  // POST /profile/upload-document?doc_type=&profile_type=  (multipart file)
  uploadDocument: (docType: string, file: File, profileType: ProfileType = 'undergraduate') => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/profile/upload-document', form, {
      params: { doc_type: docType, profile_type: profileType },
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// ── AI agents / chat ────────────────────────────────────────────────────────
// backend/app/api/v1/agents.py — prefix /agents
export const agentApi = {
  // POST /agents/run  { query, session_id?, profile_type?, agents? }
  run: (payload: {
    query: string
    session_id?: string
    profile_type?: ProfileType
    agents?: string[]
  }) => api.post('/agents/run', payload),

  // POST /agents/chat  { message, session_id?, profile_type?, history? }
  chat: (payload: {
    message: string
    session_id?: string
    profile_type?: ProfileType
    history?: { role: string; content: string }[]
  }) => api.post('/agents/chat', payload),

  // GET /agents/sessions
  getSessions: () => api.get('/agents/sessions'),

  // GET /agents/sessions/{session_id}
  getSession: (sessionId: string) => api.get(`/agents/sessions/${sessionId}`),

  // DELETE /agents/sessions/{session_id}
  deleteSession: (sessionId: string) => api.delete(`/agents/sessions/${sessionId}`),

  // GET /agents/logs?session_id=&limit=
  getLogs: (params?: { session_id?: string; limit?: number }) =>
    api.get('/agents/logs', { params }),
}

// ── Reports ─────────────────────────────────────────────────────────────────
// backend/app/api/v1/reports.py — prefix /reports
export const reportApi = {
  // GET /reports
  list: () => api.get('/reports'),

  // POST /reports/generate  { session_id, report_type?, profile_type?, ... }
  generate: (payload: {
    session_id: string
    report_type?: string
    profile_type?: ProfileType
    send_email?: boolean
    email_recipient?: string
  }) => api.post('/reports/generate', payload),

  // GET /reports/{report_id}/download  (PDF blob)
  download: (id: string) =>
    api.get(`/reports/${id}/download`, { responseType: 'blob' }),

  // POST /reports/email  { report_id, recipient, subject?, message? }
  email: (payload: {
    report_id: string
    recipient: string
    subject?: string
    message?: string
  }) => api.post('/reports/email', payload),

  // DELETE /reports/{report_id}
  delete: (id: string) => api.delete(`/reports/${id}`),
}

// ── HITL approvals ──────────────────────────────────────────────────────────
// backend/app/api/v1/approvals.py — prefix /approvals (not yet used by UI)
export const approvalApi = {
  list: () => api.get('/approvals'),
  get: (id: string) => api.get(`/approvals/${id}`),
  approve: (id: string, payload?: Record<string, unknown>) =>
    api.post(`/approvals/${id}/approve`, payload),
  deny: (id: string, payload?: Record<string, unknown>) =>
    api.post(`/approvals/${id}/deny`, payload),
}

// ── Auth ────────────────────────────────────────────────────────────────────
// GET /auth/me returns the shared guest user. There are no login/register
// endpoints yet: every visitor shares one demo profile/reports/sessions.
export const authApi = {
  me: () => api.get('/auth/me'),
}

export default api
