import apiClient from './client';

export async function fetchAnalyticsSummary() {
  const { data } = await apiClient.get('/admin/analytics/summary');
  return data;
}

export async function downloadReportsCsv(statusFilter = '') {
  const params = statusFilter ? { status: statusFilter } : {};
  const response = await apiClient.get('/admin/analytics/export/reports.csv', {
    params,
    responseType: 'blob',
  });
  const blobUrl = window.URL.createObjectURL(new Blob([response.data], { type: 'text/csv;charset=utf-8;' }));
  const link = document.createElement('a');
  link.href = blobUrl;
  link.download = statusFilter ? `roadcare_reports_${statusFilter}.csv` : 'roadcare_reports_all.csv';
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}
