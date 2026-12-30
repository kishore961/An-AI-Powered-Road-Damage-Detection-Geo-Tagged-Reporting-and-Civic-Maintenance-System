import apiClient from './client';

export async function fetchAiStatus() {
  const { data } = await apiClient.get('/ai/status');
  return data;
}

export async function runRoadDamageDetection(file, reportId = null) {
  const formData = new FormData();
  formData.append('file', file);
  if (reportId !== null && reportId !== '') {
    formData.append('report_id', String(reportId));
  }

  const { data } = await apiClient.post('/ai/detect', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  });
  return data;
}

export async function fetchAdminAiMonitoring() {
  const { data } = await apiClient.get('/ai/admin/monitoring');
  return data;
}
