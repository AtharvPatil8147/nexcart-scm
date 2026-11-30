/**
 * NexCart — API Client
 * Axios instance + typed query functions for every endpoint.
 */

import axios from 'axios';

const client = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' },
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('nexcart_access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ── Response Interceptor ────────────────────────────────────
client.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginRequest = error.config?.url?.includes('/auth/login');
    const isOnLoginPage = window.location.pathname === '/login';

    if (error.response?.status === 401 && !isLoginRequest && !isOnLoginPage) {
      localStorage.removeItem('nexcart_access_token');
      localStorage.removeItem('nexcart_user');
      window.location.href = '/login';
    } else if (!error.response) {
      console.error('Network error: Cannot reach server');
    }
    return Promise.reject(error);
  }
);


// ── Dashboard & Health ──────────────────────────────────────
export const getHealth = () => client.get('/health').then(r => r.data);
export const login = (data) => client.post('/auth/login', data).then(r => r.data);
export const getCurrentUser = () => client.get('/auth/me').then(r => r.data);
export const testDbConnection = () => client.get('/health/db').then(r => r.data);
export const getStats = () => client.get('/dashboard/stats').then(r => r.data);
export const askAssistant = (message) => client.post('/assistant/chat', { message }).then(r => r.data);
export const getDailyDigest = () => client.get('/assistant/digest').then(r => r.data);
export const getSkuRiskExplanation = (skuId) => client.get(`/assistant/skus/${encodeURIComponent(skuId)}/explanation`).then(r => r.data);

// ── SKUs ────────────────────────────────────────────────────
export const getSkus = (params = {}) => client.get('/skus', { params }).then(r => r.data);
export const getSku = (skuId) => client.get(`/skus/${skuId}`).then(r => r.data);
export const createSku = (data) => client.post('/skus', data).then(r => r.data);
export const updateSku = (skuId, data) => client.patch(`/skus/${skuId}`, data).then(r => r.data);
export const overrideSkuRisk = (skuId, data) => client.patch(`/skus/${skuId}/risk`, data).then(r => r.data);

// ── Disruptions ─────────────────────────────────────────────
export const getDisruptions = (params = {}) => client.get('/disruptions', { params }).then(r => r.data);
export const getDisruption = (eventId) => client.get(`/disruptions/${eventId}`).then(r => r.data);

// ── Signals ─────────────────────────────────────────────────
export const getSignalHistory = (params = {}) => client.get('/signals/history', { params }).then(r => r.data);
export const ingestSignal = (data) => client.post('/signals/ingest', data).then(r => r.data);

// ── Nudges ──────────────────────────────────────────────────
export const getNudges = (params = {}) => client.get('/nudges', { params }).then(r => r.data);
export const getNudge = (campaignId) => client.get(`/nudges/${campaignId}`).then(r => r.data);
export const updateNudgeStatus = (campaignId, data) => client.patch(`/nudges/${campaignId}/status`, data).then(r => r.data);

// ── Analytics ───────────────────────────────────────────────
export const getRiskTrend = () => client.get('/analytics/risk-trend').then(r => r.data);
export const getNudgeConversion = () => client.get('/analytics/nudge-conversion').then(r => r.data);

// ── Agents ──────────────────────────────────────────────────
export const triggerDisruptionAgent = () => client.post('/agents/run-disruption').then(r => r.data);
export const triggerNudgeAgent = (skuIds = []) => client.post('/agents/run-nudge', { sku_ids: skuIds }).then(r => r.data);

// ── Customers ───────────────────────────────────────────────
export const getCustomers = (params = {}) => client.get('/customers', { params }).then(r => r.data);
export const createCustomer = (data) => client.post('/customers', data).then(r => r.data);

export const getUsers = (params = {}) => client.get('/users', { params }).then(r => r.data);
export const createUser = (data) => client.post('/users', data).then(r => r.data);
export const updateUser = (id, data) => client.patch(`/users/${id}`, data).then(r => r.data);
export const setUserStatus = (id, active) => client.patch(`/users/${id}/status`, { active }).then(r => r.data);
export const resetUserPassword = (id, password) => client.post(`/users/${id}/reset-password`, { password }).then(r => r.data);
export const getAuditLogs = (limit = 100) => client.get('/users/audit/logs', { params: { limit } }).then(r => r.data);

export default client;

// ✓ client.js complete
