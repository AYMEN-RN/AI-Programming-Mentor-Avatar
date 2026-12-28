/**
 * API Service for AI Programming Mentor
 * Handles all HTTP requests to the FastAPI backend.
 */

import axios from 'axios';

// Use environment variable or default to /api (Vite/Nginx proxy to backend:8000)
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000, // 3 minutes for CPU LLM + RAG inference
  headers: {
    'Content-Type': 'application/json',
  },
});

export const checkHealth = async () => {
  const response = await apiClient.get('/health');
  return response.data;
};

export const analyzeCode = async (code, explainLines = true, topK = 3) => {
  const response = await apiClient.post('/analyze', {
    code,
    explain_lines: explainLines,
    top_k: topK,
  });
  return response.data;
};

export const runTests = async (code, tests, timeoutSeconds = 5) => {
  const response = await apiClient.post('/tests/run', {
    code,
    tests,
    timeout_seconds: timeoutSeconds,
  });
  return response.data;
};

/**
 * Generate pytest tests dynamically from the current code (AST/regex function
 * extraction + LLM + deterministic fallback) and execute them in the sandbox.
 */
export const generateTests = async (code, language = 'auto', timeoutSeconds = 5) => {
  const response = await apiClient.post('/tests/generate', {
    code,
    language,
    timeout_seconds: timeoutSeconds,
  });
  return response.data;
};

/**
 * Repair any Python script through the backend LLM/AST fixer (/fix).
 */
export const fixCode = async (
  code,
  detectionResult = null,
  question = null,
  language = 'auto'
) => {
  const response = await apiClient.post('/fix', {
    code,
    detection_result: detectionResult,
    question,
    language,
  });
  return response.data;
};

export const getMentorHelp = async (
  code,
  question = null,
  explainLines = true,
  topK = 3,
  topKDocs = 5,
  language = 'auto'
) => {
  const response = await apiClient.post('/mentor', {
    code,
    question,
    explain_lines: explainLines,
    top_k: topK,
    top_k_docs: topKDocs,
    language,
  });
  return response.data;
};

export const handleApiError = (error) => {
  if (error?.code === 'ECONNABORTED' || /timeout/i.test(error?.message || '')) {
    return 'Request timed out. The local LLM may still be loading; please try again.';
  }
  if (error?.response) {
    const status = error.response.status;
    const detail = error.response.data?.detail || error.response.data?.message;
    const safeDetail = typeof detail === 'string' ? detail : JSON.stringify(detail || '');
    if (status === 422) {
      return `Validation error: ${safeDetail || 'Invalid request data'}`;
    }
    if (status === 503) {
      return `Service unavailable: ${safeDetail || 'The service is temporarily unavailable'}`;
    }
    if (status >= 500) {
      return `Server error: ${safeDetail || 'An internal server error occurred'}`;
    }
    return safeDetail || `Error ${status}: request failed`;
  }
  if (error?.request) {
    return 'Network error: unable to reach the backend. Check that FastAPI is running on port 8000.';
  }
  return `Error: ${error?.message || 'unknown error'}`;
};

export default {
  checkHealth,
  analyzeCode,
  runTests,
  generateTests,
  fixCode,
  getMentorHelp,
  handleApiError,
};
