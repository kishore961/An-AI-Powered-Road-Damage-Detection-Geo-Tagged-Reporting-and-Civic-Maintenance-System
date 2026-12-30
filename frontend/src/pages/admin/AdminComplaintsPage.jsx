import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, RefreshCw, Search } from 'lucide-react';
import { fetchAdminReports, updateAdminReport } from '../../api/admin';
import { REPORT_STATUS_OPTIONS } from '../../api/map';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

const STATUS_BADGE = {
  submitted: 'navy',
  under_review: 'amber',
  verified: 'teal',
  in_progress: 'teal',
  resolved: 'green',
  rejected: 'red',
};

export default function AdminComplaintsPage() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [selected, setSelected] = useState(null);
  const [editForm, setEditForm] = useState({ status: 'verified', priority: 'medium', admin_notes: '' });
  const [saving, setSaving] = useState(false);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchAdminReports({ search, status: statusFilter });
      setReports(data);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load complaints.'));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const openEditor = (r) => {
    setSelected(r);
    setEditForm({
      status: r.status,
      priority: r.priority,
      admin_notes: r.admin_notes || '',
    });
    setSuccess('');
    setError('');
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!selected) return;
    setSaving(true);
    setError('');
    setSuccess('');
    try {
      await updateAdminReport(selected.id, editForm);
      setSuccess(`Updated complaint ${selected.report_code} (logged in admin_logs).`);
      setSelected(null);
      await loadReports();
    } catch (err) {
      setError(extractApiError(err, 'Could not update complaint.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout
      mode="admin"
      title="Complaint Management"
      subtitle="Verify citizen complaints, set priorities, and update repair statuses"
    >
      <div className="rc-card p-3 mb-4">
        <div className="row g-2 align-items-center">
          <div className="col-md-5">
            <div className="input-group input-group-sm">
              <span className="input-group-text bg-white"><Search size={14} /></span>
              <input
                type="text"
                className="form-control"
                placeholder="Search by code, title, or address…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
          <div className="col-md-4">
            <select
              className="form-select form-select-sm"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              {REPORT_STATUS_OPTIONS.map((opt) => (
                <option key={opt.value || 'all'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div className="col-md-3 d-flex justify-content-md-end">
            <button
              type="button"
              onClick={loadReports}
              className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </div>
      </div>

      <ErrorAlert message={error} className="mb-3" />
      {success && (
        <div className="alert alert-success small d-flex align-items-center gap-2 rounded-3 mb-3">
          <CheckCircle2 size={16} /> {success}
        </div>
      )}

      {selected && (
        <div className="rc-card p-4 mb-4 border-info">
          <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
            Update Complaint: <span className="font-monospace">{selected.report_code}</span> —{' '}
            {selected.title}
          </h6>
          <form onSubmit={handleSave} className="row g-3">
            <div className="col-md-4">
              <label className="form-label small fw-semibold">Status</label>
              <select
                className="form-select form-select-sm"
                value={editForm.status}
                onChange={(e) => setEditForm((p) => ({ ...p, status: e.target.value }))}
              >
                {REPORT_STATUS_OPTIONS.filter((o) => o.value).map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-semibold">Priority</label>
              <select
                className="form-select form-select-sm"
                value={editForm.priority}
                onChange={(e) => setEditForm((p) => ({ ...p, priority: e.target.value }))}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
            <div className="col-12">
              <label className="form-label small fw-semibold">Admin Notes</label>
              <textarea
                rows={2}
                className="form-control form-control-sm"
                value={editForm.admin_notes}
                onChange={(e) => setEditForm((p) => ({ ...p, admin_notes: e.target.value }))}
              />
            </div>
            <div className="col-12 d-flex gap-2">
              <button type="submit" disabled={saving} className="btn btn-sm btn-rc-primary">
                {saving ? 'Saving…' : 'Save Status Update'}
              </button>
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary"
                onClick={() => setSelected(null)}
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="rc-card p-0 overflow-hidden">
        {loading ? (
          <div className="p-5 text-center"><div className="spinner-border text-info" /></div>
        ) : reports.length === 0 ? (
          <div className="p-5 text-center small text-muted">No complaints match your filters.</div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th>Code / Title</th>
                  <th>Reporter</th>
                  <th>Severity</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Orders</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <div className="font-monospace text-muted" style={{ fontSize: '0.72rem' }}>
                        {r.report_code}
                      </div>
                      <div className="fw-semibold">{r.title}</div>
                    </td>
                    <td>
                      <div>{r.reporter_name}</div>
                      <div className="text-muted" style={{ fontSize: '0.75rem' }}>{r.reporter_email}</div>
                    </td>
                    <td className="text-capitalize">{r.overall_severity}</td>
                    <td className="text-capitalize fw-semibold">{r.priority}</td>
                    <td>
                      <StatusBadge variant={STATUS_BADGE[r.status] || 'navy'}>
                        {r.status.replace(/_/g, ' ')}
                      </StatusBadge>
                    </td>
                    <td>{r.maintenance_count}</td>
                    <td className="text-end">
                      <div className="d-inline-flex gap-1">
                        <Link to={`/reports/${r.id}`} className="btn btn-sm btn-light border">
                          View
                        </Link>
                        <button
                          type="button"
                          onClick={() => openEditor(r)}
                          className="btn btn-sm btn-rc-outline"
                        >
                          Manage
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
