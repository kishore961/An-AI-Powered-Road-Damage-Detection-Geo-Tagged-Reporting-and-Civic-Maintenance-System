import apiClient from './client';

export async function registerUser(payload) {
  const { data } = await apiClient.post('/auth/register', payload);
  return data;
}

export async function loginUser(payload) {
  const { data } = await apiClient.post('/auth/login', payload);
  return data;
}

export async function loginAdmin(payload) {
  const { data } = await apiClient.post('/auth/admin/login', payload);
  return data;
}

export async function fetchCurrentUser() {
  const { data } = await apiClient.get('/auth/me');
  return data;
}

export async function verifyAdminSession() {
  const { data } = await apiClient.get('/auth/admin/verify');
  return data;
}

export async function logoutUser() {
  const { data } = await apiClient.post('/auth/logout');
  return data;
}

export async function fetchApiHealth() {
  const { data } = await apiClient.get('/health');
  return data;
}

export async function fetchDbHealth() {
  const { data } = await apiClient.get('/health/db');
  return data;
}
