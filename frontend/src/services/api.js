import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const TOKEN_KEY = 'finops_token'

const api = axios.create({
  baseURL: API_URL,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const auth = {
  register: (payload) => api.post('/api/auth/register', payload),
  login: (payload) => api.post('/api/auth/login', payload),
  setToken: (token) => localStorage.setItem(TOKEN_KEY, token),
  getToken: () => localStorage.getItem(TOKEN_KEY),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export const dashboard = {
  summary: () => api.get('/api/dashboard/summary'),
}

export const awsAccounts = {
  list: () => api.get('/api/aws-accounts'),
  create: (payload) => api.post('/api/aws-accounts', payload),
  test: (id) => api.post(`/api/aws-accounts/${id}/test`),
  credentialsStatus: () => api.get('/api/aws-accounts/base-credentials/status'),
  saveCredentials: (payload) => api.post('/api/aws-accounts/base-credentials', payload),
}

export const collection = {
  run: (payload) => api.post('/api/collection/run', payload),
  history: (accountId, service) => api.get(`/api/collection/history/${accountId}`, { params: { service } }),
  latestResources: (accountId, service) => api.get(`/api/collection/resources/latest/${accountId}`, { params: { service } }),
}

export const findings = {
  list: (params) => api.get('/api/findings', { params }),
}

export const iamAudit = {
  get: (accountId, params) => api.get(`/api/iam-audit/${accountId}`, { params }),
}

export default api
