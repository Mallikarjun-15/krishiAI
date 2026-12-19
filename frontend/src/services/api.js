import axios from 'axios';

const API_BASE = import.meta.env.VITE_BACKEND_URL || '';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('krishiai_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  register: (data) => api.post('/api/auth/register', data),
  login: (data) => api.post('/api/auth/login', data),
  me: () => api.get('/api/auth/me'),
  updateProfile: (data) => api.put('/api/auth/profile', data),
};

export const diseaseApi = {
  info: () => api.get('/api/disease/info'),
  predict: (formData) =>
    api.post('/api/disease/predict', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  history: () => api.get('/api/disease/history'),
  reportUrl: (predictionId) => `${API_BASE}/api/disease/report/${predictionId}`,
  artifactUrl: (filename) => `${API_BASE}/api/disease/artifacts/${filename}`,
};

export const cropApi = {
  info: () => api.get('/api/crop/info'),
  recommend: (data) => api.post('/api/crop/recommend', data),
  history: () => api.get('/api/crop/history'),
  reportUrl: (recommendationId) => `${API_BASE}/api/crop/report/${recommendationId}`,
  artifactUrl: (filename) => `${API_BASE}/api/crop/artifacts/${filename}`,
};

export const weatherApi = {
  current: (params) => api.get('/api/weather/current', { params }),
  history: () => api.get('/api/weather/history'),
};

export const governmentApi = {
  schemes: (params) => api.get('/api/government/schemes', { params }),
  ask: (data) => api.post('/api/government/ask', data),
  notifications: (params) => api.get('/api/government/notifications', { params }),
  unread: () => api.get('/api/government/notifications/unread'),
  markRead: (id) => api.patch(`/api/notifications/${id}/read`),
  markAllRead: () => api.patch('/api/notifications/read-all'),
  monitoringStatus: () => api.get('/api/government/monitoring/status'),
  runMonitoring: () => api.post('/api/government/monitoring/run'),
  adminOverview: () => api.get('/api/admin/overview'),
  adminLogs: (params) => api.get('/api/admin/monitoring/logs', { params }),
  toggleMonitoring: (enabled) => api.post('/api/admin/monitoring/toggle', { enabled }),
};

export const chatApi = {
  send: (payload, isMultipart = false) =>
    api.post(
      '/api/chat',
      payload,
      isMultipart ? { headers: { 'Content-Type': 'multipart/form-data' } } : undefined
    ),
  history: (params) => api.get('/api/chat/history', { params }),
  clearHistory: (params) => api.delete('/api/chat/history', { params }),
};

export const voiceApi = {
  transcribe: (formData) =>
    api.post('/api/voice/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  ask: (formData) =>
    api.post('/api/voice/ask', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 90000,
    }),
  tts: (data) => api.post('/api/voice/tts', data),
};

export const systemApi = {
  health: () => api.get('/api/health'),
};

export default api;
