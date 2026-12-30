import apiClient from './client';

export async function fetchAdminOverview() {
  const { data } = await apiClient.get('/admin/overview');
  return data;
}

export async function fetchAdminUsers({ search = '', role = '' } = {}) {
  const params = {};
  if (search.trim()) params.search = search.trim();
  if (role) params.role = role;
  const { data } = await apiClient.get('/admin/users', { params });
  return data;
}

export async function updateAdminUser(userId, payload) {
  const { data } = await apiClient.patch(`/admin/users/${userId}`, payload);
  return data;
}

export async function fetchAdminReports({ search = '', status = '', severity = '' } = {}) {
  const params = {};
  if (search.trim()) params.search = search.trim();
  if (status) params.status = status;
  if (severity) params.severity = severity;
  const { data } = await apiClient.get('/admin/reports', { params });
  return data;
}

export async function updateAdminReport(reportId, payload) {
  const { data } = await apiClient.patch(`/admin/reports/${reportId}`, payload);
  return data;
}

export async function fetchMaintenanceRecords({ status = '', reportId = '' } = {}) {
  const params = {};
  if (status) params.status = status;
  if (reportId) params.report_id = reportId;
  const { data } = await apiClient.get('/admin/maintenance', { params });
  return data;
}

export async function createMaintenanceRecord(payload) {
  const { data } = await apiClient.post('/admin/maintenance', payload);
  return data;
}

export async function updateMaintenanceRecord(recordId, payload) {
  const { data } = await apiClient.patch(`/admin/maintenance/${recordId}`, payload);
  return data;
}

export async function deleteMaintenanceRecord(recordId) {
  const { data } = await apiClient.delete(`/admin/maintenance/${recordId}`);
  return data;
}

export const MAINTENANCE_TYPES = [
  { value: 'patching', label: 'Patching' },
  { value: 'resurfacing', label: 'Resurfacing' },
  { value: 'crack_sealing', label: 'Crack Sealing' },
  { value: 'drainage_fix', label: 'Drainage Fix' },
  { value: 'temporary_repair', label: 'Temporary Repair' },
  { value: 'inspection', label: 'Inspection' },
  { value: 'other', label: 'Other' },
];

export const MAINTENANCE_STATUSES = [
  { value: 'scheduled', label: 'Scheduled' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'completed', label: 'Completed' },
  { value: 'on_hold', label: 'On Hold' },
  { value: 'cancelled', label: 'Cancelled' },
];
