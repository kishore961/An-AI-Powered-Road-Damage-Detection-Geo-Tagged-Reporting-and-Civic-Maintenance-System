import apiClient from './client';

export const REPORT_STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'submitted', label: 'Submitted' },
  { value: 'under_review', label: 'Under Review' },
  { value: 'verified', label: 'Verified' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'resolved', label: 'Resolved' },
  { value: 'rejected', label: 'Rejected' },
];

export async function fetchMapLocations(statusFilter = '') {
  const params = statusFilter ? { status: statusFilter } : {};
  const { data } = await apiClient.get('/map/locations', { params });
  return data;
}
