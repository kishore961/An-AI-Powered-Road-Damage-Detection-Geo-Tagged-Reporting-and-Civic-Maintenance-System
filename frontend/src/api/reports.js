import apiClient from './client';

export async function submitRoadReport(fields, file) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('title', fields.title);
  if (fields.description) formData.append('description', fields.description);
  if (fields.location_address) formData.append('location_address', fields.location_address);
  if (fields.landmark) formData.append('landmark', fields.landmark);
  if (fields.latitude !== null && fields.latitude !== undefined) {
    formData.append('latitude', String(fields.latitude));
    formData.append('longitude', String(fields.longitude));
    formData.append('location_source', fields.location_source || 'gps');
    if (fields.gps_accuracy_meters !== null && fields.gps_accuracy_meters !== undefined) {
      formData.append('gps_accuracy_meters', String(fields.gps_accuracy_meters));
    }
  } else {
    formData.append('location_source', 'unavailable');
  }

  const { data } = await apiClient.post('/reports', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  });
  return data;
}

export async function fetchMyReports({ search = '', status = '' } = {}) {
  const params = {};
  if (search.trim()) params.search = search.trim();
  if (status) params.status = status;
  const { data } = await apiClient.get('/reports/me', { params });
  return data;
}

export async function fetchReportDetail(reportId) {
  const { data } = await apiClient.get(`/reports/${reportId}`);
  return data;
}

export async function updateMyReport(reportId, payload) {
  const { data } = await apiClient.patch(`/reports/${reportId}`, payload);
  return data;
}
