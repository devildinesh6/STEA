// frontend/src/api/client.js
// ============================================================
// API Client — All calls to FastAPI backend
//
// Design:
//   → Single axios instance (base URL configured once)
//   → All API calls in one place (easy to update)
//   → Clean error handling
// ============================================================

import axios from 'axios';

// ─── Base axios instance ──────────────────────────────────
const api = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
});

// ─── Health & Status ──────────────────────────────────────
export const getHealth = () =>
  api.get('/health');

export const getPollingStatus = () =>
  api.get('/polling/status');

export const getStats = () =>
  api.get('/polling/stats');

export const startPolling = () =>
  api.post('/polling/start');

export const stopPolling = () =>
  api.post('/polling/stop');

// ─── Tickets ──────────────────────────────────────────────
export const getTickets = (limit = 50) =>
  api.get('/tickets/', { params: { limit } });

export const getTicket = (ticketId) =>
  api.get(`/tickets/${ticketId}`);

export const createTicket = (ticketData) =>
  api.post('/tickets/', ticketData);

export const enrichTicket = (ticketId) =>
  api.post(`/tickets/${ticketId}/enrich`);

export default api;