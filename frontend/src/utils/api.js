/**
 * Centralized API Client with built-in logging & observability.
 * 
 * Features:
 * - Axios interceptors for request/response timing
 * - Structured console logging with duration, status, errors
 * - Request correlation IDs (passed to backend)
 * - User email forwarding for log correlation
 * - Error categorization (network, auth, server, client)
 * - Performance metrics (API call count, avg latency)
 * 
 * Usage:
 *   import api from '../utils/api';
 *   const response = await api.get('/api/chat/sessions');
 *   const response = await api.post('/api/chat', { message: '...' });
 */

import axios from 'axios';

// ─── In-Memory Metrics ──────────────────────────────────

const metrics = {
    totalRequests: 0,
    successCount: 0,
    errorCount: 0,
    totalDurationMs: 0,
    errors: [],

    get avgLatencyMs() {
        return this.totalRequests > 0
            ? Math.round(this.totalDurationMs / this.totalRequests)
            : 0;
    },

    /** Get a summary of API metrics (useful for debugging). */
    getSummary() {
        return {
            totalRequests: this.totalRequests,
            successCount: this.successCount,
            errorCount: this.errorCount,
            avgLatencyMs: this.avgLatencyMs,
            errorRate: this.totalRequests > 0
                ? `${((this.errorCount / this.totalRequests) * 100).toFixed(1)}%`
                : '0%',
            recentErrors: this.errors.slice(-5),
        };
    },

    reset() {
        this.totalRequests = 0;
        this.successCount = 0;
        this.errorCount = 0;
        this.totalDurationMs = 0;
        this.errors = [];
    },
};

// ─── Helper Functions ──────────────────────────────────

function generateRequestId() {
    return Math.random().toString(36).substring(2, 10);
}

function getUserEmail() {
    try {
        const token = localStorage.getItem('token');
        if (!token) return null;
        const payload = JSON.parse(atob(token.split('.')[1]));
        return payload.sub || null;
    } catch {
        return null;
    }
}

function categorizeError(error) {
    if (!error.response) return 'NETWORK_ERROR';
    const status = error.response.status;
    if (status === 401 || status === 403) return 'AUTH_ERROR';
    if (status >= 500) return 'SERVER_ERROR';
    if (status >= 400) return 'CLIENT_ERROR';
    return 'UNKNOWN';
}

function formatDuration(ms) {
    if (ms < 1000) return `${ms}ms`;
    return `${(ms / 1000).toFixed(1)}s`;
}

// ─── Create Axios Instance ─────────────────────────────

const api = axios.create({
    baseURL: '',
    timeout: 120000, // 2 min timeout for LLM calls
});

// ─── Request Interceptor ──────────────────────────────

api.interceptors.request.use(
    (config) => {
        // Attach timing metadata
        config._startTime = performance.now();
        config._requestId = generateRequestId();

        // Set correlation headers
        config.headers['X-Request-ID'] = config._requestId;

        const userEmail = getUserEmail();
        if (userEmail) {
            config.headers['X-User-Email'] = userEmail;
        }

        // Set auth token
        const token = localStorage.getItem('token');
        if (token) {
            config.headers['Authorization'] = `Bearer ${token}`;
        }

        console.log(
            `%c→ ${config.method?.toUpperCase()} ${config.url}`,
            'color: #3b82f6; font-weight: bold;',
            `[${config._requestId}]`
        );

        metrics.totalRequests++;
        return config;
    },
    (error) => {
        console.error('Request setup failed:', error.message);
        return Promise.reject(error);
    }
);

// ─── Response Interceptor ─────────────────────────────

api.interceptors.response.use(
    (response) => {
        const duration = Math.round(performance.now() - response.config._startTime);
        metrics.totalDurationMs += duration;
        metrics.successCount++;

        const serverTime = response.headers['x-response-time-ms'];
        const requestId = response.config._requestId;

        console.log(
            `%c← ${response.config.method?.toUpperCase()} ${response.config.url} → ${response.status} (${formatDuration(duration)})`,
            'color: #22c55e; font-weight: bold;',
            `[${requestId}]`,
            serverTime ? `server: ${serverTime}ms` : ''
        );

        return response;
    },
    (error) => {
        const config = error.config || {};
        const duration = config._startTime
            ? Math.round(performance.now() - config._startTime)
            : 0;

        metrics.totalDurationMs += duration;
        metrics.errorCount++;

        const category = categorizeError(error);
        const status = error.response?.status || 'N/A';
        const errorMsg = error.response?.data?.error || error.message;

        const errorEntry = {
            timestamp: new Date().toISOString(),
            method: config.method?.toUpperCase(),
            url: config.url,
            status,
            category,
            message: errorMsg,
            duration,
            requestId: config._requestId,
        };

        metrics.errors.push(errorEntry);
        if (metrics.errors.length > 50) metrics.errors.shift(); // Cap at 50

        console.error(
            `%c← ${config.method?.toUpperCase()} ${config.url} → ${status} (${formatDuration(duration)}) [${category}]`,
            'color: #ef4444; font-weight: bold;',
            `[${config._requestId}]`,
            errorMsg
        );

        // Auto-redirect on 401
        if (status === 401) {
            localStorage.removeItem('token');
            if (window.location.pathname !== '/login') {
                console.warn('Session expired — redirecting to login');
                window.location.href = '/login';
            }
        }

        return Promise.reject(error);
    }
);

// ─── Export ────────────────────────────────────────────

export { metrics as apiMetrics };
export default api;
