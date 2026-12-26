/**
 * API Service for AI Programming Mentor
 * Handles all HTTP requests to the backend
 */

import axios from 'axios';

// Use environment variable or default to /api for Docker setup
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

// Create axios instance with default config
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000, // 3 minutes for CPU LLM + RAG inference
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    console.log(`🔵 API Request: ${config.method.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('❌ API Request Error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor
apiClient.interceptors.response.use(
  (response) => {
    console.log(`✅ API Response: ${response.config.url}`, response.status);
    return response;
  },
  (error) => {
    console.error('❌ API Response Error:', error.response?.status, error.message);
    return Promise.reject(error);
  }
);

/**
 * Health check endpoint
 * @returns {Promise<Object>} Health status
 */
export const checkHealth = async () => {
  const response = await apiClient.get('/health');
  return response.data;
};

/**
 * Analyze Python code for defects
 * @param {string} code - Python code to analyze
 * @param {boolean} explainLines - Whether to explain suspected lines
 * @param {number} topK - Number of top predictions
 * @returns {Promise<Object>} Analysis results
 */
export const analyzeCode = async (code, explainLines = true, topK = 3) => {
  const response = await apiClient.post('/analyze', {
    code,
    explain_lines: explainLines,
    top_k: topK,
  });
  return response.data;
};

/**
 * Run tests on Python code
 * @param {string} code - Python code to test
 * @param {string} tests - Test code
 * @param {number} timeoutSeconds - Test timeout in seconds
 * @returns {Promise<Object>} Test results
 */
export const runTests = async (code, tests, timeoutSeconds = 5) => {
  const response = await apiClient.post('/tests/run', {
    code,
    tests,
    timeout_seconds: timeoutSeconds,
  });
  return response.data;
};

/**
 * Get mentor explanation with RAG
 * @param {string} code - Python code
 * @param {string} question - Optional user question
 * @param {boolean} explainLines - Whether to explain suspected lines
 * @param {number} topK - Number of top predictions
 * @param {number} topKDocs - Number of documents to retrieve
 * @returns {Promise<Object>} Mentor response with explanation and sources
 */
export const getMentorHelp = async (
  code,
  question = null,
  explainLines = true,
  topK = 3,
  topKDocs = 5
) => {
  const response = await apiClient.post('/mentor', {
    code,
    question,
    explain_lines: explainLines,
    top_k: topK,
    top_k_docs: topKDocs,
  });
  return response.data;
};

/**
 * Handle API errors with user-friendly messages
 * @param {Error} error - Axios error object
 * @returns {string} User-friendly error message
 */
export const handleApiError = (error) => {
  if (error.response) {
    // Server responded with error status
    const status = error.response.status;
    const detail = error.response.data?.detail || error.response.data?.message;

    if (status === 422) {
      return `Validation Error: ${detail || 'Invalid request data'}`;
    } else if (status === 503) {
      return `Service Unavailable: ${detail || 'The service is temporarily unavailable'}`;
    } else if (status >= 500) {
      return `Server Error: ${detail || 'An internal server error occurred'}`;
    } else {
      return detail || `Error ${status}: Request failed`;
    }
  } else if (error.request) {
    // Request made but no response received
    return 'Network Error: Unable to reach the server. Please check your connection.';
  } else {
    // Something else happened
    return `Error: ${error.message}`;
  }
};

export default {
  checkHealth,
  analyzeCode,
  runTests,
  getMentorHelp,
  handleApiError,
};
