import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

export const TOKEN_STORAGE_KEY = 'roadcare_access_token';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
});

// Attach Bearer JWT automatically if present in localStorage
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/**
 * Extract a clear, beginner-friendly error message from FastAPI's structured
 * error envelope: { success: false, error: { code, message, details } }
 */
export function extractApiError(error, fallback = 'Something went wrong. Please try again.') {
  if (!error) return fallback;

  const payload = error.response?.data;
  if (payload?.error) {
    const details = payload.error.details;
    if (Array.isArray(details) && details.length > 0) {
      return details
        .map((item) => (item.field ? `${item.field.replace(/^body\./, '')}: ${item.message}` : item.message))
        .join(' | ');
    }
    if (payload.error.message) {
      return payload.error.message;
    }
  }

  if (typeof payload?.detail === 'string') {
    return payload.detail;
  }

  if (error.code === 'ERR_NETWORK') {
    return 'Cannot reach the RoadCare AI backend server. Make sure FastAPI is running on port 8000.';
  }

  return error.message || fallback;
}

export default apiClient;
