import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 60000,
})

// Questions
export const getQuestions = (params) => api.get('/questions', { params })
export const getQuestion = (id) => api.get(`/questions/${id}`)
export const createQuestion = (data) => api.post('/questions', data)
export const updateQuestion = (id, data) => api.put(`/questions/${id}`, data)
export const deleteQuestion = (id) => api.delete(`/questions/${id}`)
export const generateQuestions = (data) => api.post('/questions/generate', data)

// Papers
export const getPapers = (params) => api.get('/papers', { params })
export const getPaper = (id) => api.get(`/papers/${id}`)
export const createPaper = (data) => api.post('/papers', data)
export const updatePaper = (id, data) => api.put(`/papers/${id}`, data)
export const deletePaper = (id) => api.delete(`/papers/${id}`)
export const generatePaper = (data) => api.post('/papers/generate', data)
export const exportPaper = (id, format) => api.get(`/papers/${id}/export/${format}`, { responseType: 'blob' })

// Knowledge
export const getKnowledgePoints = (params) => api.get('/knowledge', { params })
export const getKnowledgeTree = (params) => api.get('/knowledge/tree', { params })
export const createKnowledgePoint = (data) => api.post('/knowledge', data)

// Dashboard
export const getDashboardStats = () => api.get('/dashboard/stats')

export default api
