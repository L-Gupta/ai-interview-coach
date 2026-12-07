const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const TOKEN_KEY = 'access_token';

export function isAuthenticated() {
  return Boolean(sessionStorage.getItem(TOKEN_KEY));
}

export function logout() {
  sessionStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem('refresh_token');
}

async function request(path, { method = 'GET', json, form, auth = true, signal } = {}) {
  const headers = {};
  const token = sessionStorage.getItem(TOKEN_KEY);
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  if (json) headers['Content-Type'] = 'application/json';

  const response = await fetch(`${BASE_URL}/api/v1${path}`, {
    method,
    headers,
    body: json ? JSON.stringify(json) : form,
    signal,
  });

  if (!response.ok) {
    let message = 'The request could not be completed. Please try again.';
    if (response.status < 500) {
      const data = await response.json().catch(() => null);
      if (typeof data?.detail === 'string') message = data.detail;
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return response.json();
}

export function register(user) {
  return request('/auth/register', { method: 'POST', json: user, auth: false });
}

export async function login(credentials) {
  const result = await request('/auth/login', { method: 'POST', json: credentials, auth: false });
  sessionStorage.setItem(TOKEN_KEY, result.access_token);
}

export function uploadResume(file) {
  const form = new FormData();
  form.append('file', file);
  return request('/file/upload-resume', { method: 'POST', form });
}

export function getResumeStatus(resumeId) {
  return request(`/file/resume-status/${encodeURIComponent(resumeId)}`);
}

export function startInterview(settings) {
  return request('/interview/start', { method: 'POST', json: settings });
}

function interviewPath(sessionId, operation) {
  return `/interview/${encodeURIComponent(sessionId)}/${operation}`;
}

export function getNextQuestion(sessionId, signal) {
  return request(interviewPath(sessionId, 'question'), { signal });
}

export function submitAnswer(sessionId, question, answer) {
  const form = new FormData();
  form.append('question_number', String(question.question_number));
  form.append('question_text', question.question_text);
  form.append('answer_text', answer);
  return request(interviewPath(sessionId, 'answer'), { method: 'POST', form });
}

export function getInterviewReport(sessionId, signal) {
  return request(interviewPath(sessionId, 'report'), { signal });
}

export function endInterview(sessionId) {
  return request(interviewPath(sessionId, 'end'), { method: 'POST' });
}
