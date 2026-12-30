import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Plus, RefreshCw, Trash2 } from 'lucide-react';
import {
  createMaintenanceRecord,
  deleteMaintenanceRecord,
  fetchAdminReports,
  fetchMaintenanceRecords,
  MAINTENANCE_STATUSES,
  MAINTENANCE_TYPES,
  updateMaintenanceRecord,
} from '../../api/admin';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

const MAINT_BADGE = {
  scheduled: 'navy',
  in_progress: 'teal',
  completed: 'green',
  on_hold: 'amber',
  cancelled: 'red',
};

const EMPTY_FORM = {
  report_id: '',
  maintenance_type: 'patching',
  contractor_name: '',
  description: '',
  estimated_cost: '',
  actual_cost: '',
  scheduled_date: '',
  status: 'scheduled',
  completion_notes: '',
};

export default function AdminMaintenancePage() {
  const [statusFilter, setStatusFilter] = useState('');
  const [records, setRecords] = useState([]);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [recList, repList] = await Promise.all([
        fetchMaintenanceRecords({ status: statusFilter }),
        fetchAdminReports(),
      ]);
      setRecords(recList);
      setReports(repList);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load maintenance records.'));
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const startCreate = () => {
    setEditingId(null);
    setForm({ ...EMPTY_FORM, report_id: reports[0]?.id ? String(reports[0].id) : '' });
    setShowForm(true);
    setError('');
    setSuccess('');
  };

  const startEdit = (rec) => {
    setEditingId(rec.id);
    setForm({
      report_id: String(rec.report_id),
      maintenance_type: rec.maintenance_type,
      contractor_name: rec.contractor_name || '',
      description: rec.description || '',
      estimated_cost: rec.estimated_cost ?? '',
      actual_cost: rec.actual_cost ?? '',
      scheduled_date: rec.scheduled_date || '',
      status: rec.status,
      completion_notes: rec.completion_notes || '',
    });
    setShowForm(true);
    setError('');
    setSuccess('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setSuccess('');

    const payload = {
      maintenance_type: form.maintenance_type,
      contractor_name: form.contractor_name.trim() || null,
      description: form.description.trim() || null,
      estimated_cost: form.estimated_cost !== '' ? Number(form.estimated_cost) : null,
      actual_cost: form.actual_cost !== '' ? Number(form.actual_cost) : null,
      scheduled_date: form.scheduled_date || null,
      status: form.status,
      completion_notes: form.completion_notes.trim() || null,
    };

    try {
      if (editingId) {
        await updateMaintenanceRecord(editingId, payload);
        setSuccess(`Updated maintenance order #${editingId}.`);
      } else {
        await createMaintenanceRecord({ ...payload, report_id: Number(form.report_id) });
        setSuccess('Created new maintenance work order.');
      }
      setShowForm(false);
      setEditingId(null);
      await loadData();
    } catch (err) {
      setError(extractApiError(err, 'Could not save maintenance record.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (rec) => {
    if (!window.confirm(`Delete maintenance order #${rec.id} for ${rec.report_code}? This action is audited.`)) return;
    setError('');
    setSuccess('');
    try {
      await deleteMaintenanceRecord(rec.id);
      setSuccess(`Deleted maintenance order #${rec.id} (logged in admin_logs).`);
      await loadData();
    } catch (err) {
      setError(extractApiError(err, 'Could not delete maintenance record.'));
    }
  };

  return (
    <DashboardLayout
      mode="admin"
      title="Maintenance Management"
      subtitle="Create, update, and track municipal road repair work orders"
    >
      <div className="rc-card p-3 mb-4">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
          <div className="d-flex gap-2 align-items-center">
            <select
              className="form-select form-select-sm"
              style={{ minWidth: 180 }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              {MAINTENANCE_STATUSES.map((s) => (
                <option key={s.value} value={s.value}>{s.label}</option>
              ))}
            </select>
            <button
              type="button"
              onClick={loadData}
              className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
          <button
            type="button"
            onClick={startCreate}
            disabled={reports.length === 0}
            className="btn btn-sm btn-rc-primary d-inline-flex align-items-center gap-1"
          >
            <Plus size={15} /> Schedule Maintenance
          </button>
        </div>
      </div>

      <ErrorAlert message={error} className="mb-3" />
      {success && (
        <div className="alert alert-success small d-flex align-items-center gap-2 rounded-3 mb-3">
          <CheckCircle2 size={16} /> {success}
        </div>
      )}

      {showForm && (
        <div className="rc-card p-4 mb-4">
          <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
            {editingId ? `Edit Maintenance Order #${editingId}` : 'New Maintenance Work Order'}
          </h6>
          <form onSubmit={handleSubmit} className="row g-3">
            {!editingId && (
              <div className="col-md-6">
                <label className="form-label small fw-semibold">Road Report *</label>
                <select
                  required
                  className="form-select form-select-sm"
                  value={form.report_id}
                  onChange={(e) => setForm((p) => ({ ...p, report_id: e.target.value }))}
                >
                  {reports.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.report_code} — {r.title}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div className="col-md-3">
              <label className="form-label small fw-semibold">Type *</label>
              <select
                className="form-select form-select-sm"
                value={form.maintenance_type}
                onChange={(e) => setForm((p) => ({ ...p, maintenance_type: e.target.value }))}
              >
                {MAINTENANCE_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-semibold">Status *</label>
              <select
                className="form-select form-select-sm"
                value={form.status}
                onChange={(e) => setForm((p) => ({ ...p, status: e.target.value }))}
              >
                {MAINTENANCE_STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-semibold">Contractor Name</label>
              <input
                type="text"
                className="form-control form-control-sm"
                value={form.contractor_name}
                onChange={(e) => setForm((p) => ({ ...p, contractor_name: e.target.value }))}
              />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-semibold">Scheduled Date</label>
              <input
                type="date"
                className="form-control form-control-sm"
                value={form.scheduled_date}
                onChange={(e) => setForm((p) => ({ ...p, scheduled_date: e.target.value }))}
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-semibold">Est. Cost</label>
              <input
                type="number"
                min="0"
                step="0.01"
                className="form-control form-control-sm"
                value={form.estimated_cost}
                onChange={(e) => setForm((p) => ({ ...p, estimated_cost: e.target.value }))}
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-semibold">Actual Cost</label>
              <input
                type="number"
                min="0"
                step="0.01"
                className="form-control form-control-sm"
                value={form.actual_cost}
                onChange={(e) => setForm((p) => ({ ...p, actual_cost: e.target.value }))}
              />
            </div>
            <div className="col-md-6">
              <label className="form-label small fw-semibold">Work Description</label>
              <textarea
                rows={2}
                className="form-control form-control-sm"
                value={form.description}
                onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
              />
            </div>
            <div className="col-md-6">
              <label className="form-label small fw-semibold">Completion Notes</label>
              <textarea
                rows={2}
                className="form-control form-control-sm"
                value={form.completion_notes}
                onChange={(e) => setForm((p) => ({ ...p, completion_notes: e.target.value }))}
              />
            </div>
            <div className="col-12 d-flex gap-2">
              <button type="submit" disabled={saving} className="btn btn-sm btn-rc-primary">
                {saving ? 'Saving…' : editingId ? 'Save Changes' : 'Create Work Order'}
              </button>
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary"
                onClick={() => setShowForm(false)}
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
        ) : records.length === 0 ? (
          <div className="p-5 text-center small text-muted">
            {reports.length === 0
              ? 'No road complaints exist yet. Submit a report first to schedule maintenance.'
              : 'No maintenance records found for this filter.'}
          </div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th>ID / Report</th>
                  <th>Type</th>
                  <th>Contractor</th>
                  <th>Scheduled</th>
                  <th>Cost (Est / Act)</th>
                  <th>Status</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.map((rec) => (
                  <tr key={rec.id}>
                    <td>
                      <div className="font-monospace text-muted" style={{ fontSize: '0.72rem' }}>
                        #{rec.id} · {rec.report_code}
                      </div>
                      <div className="fw-semibold">{rec.report_title}</div>
                    </td>
                    <td className="text-capitalize">{rec.maintenance_type.replace(/_/g, ' ')}</td>
                    <td>{rec.contractor_name || '—'}</td>
                    <td>{rec.scheduled_date || '—'}</td>
                    <td>
                      {rec.estimated_cost ?? '—'} / {rec.actual_cost ?? '—'}
                    </td>
                    <td>
                      <StatusBadge variant={MAINT_BADGE[rec.status] || 'navy'}>
                        {rec.status.replace(/_/g, ' ')}
                      </StatusBadge>
                    </td>
                    <td className="text-end">
                      <div className="d-inline-flex gap-1">
                        <button
                          type="button"
                          onClick={() => startEdit(rec)}
                          className="btn btn-sm btn-rc-outline"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(rec)}
                          className="btn btn-sm btn-outline-danger"
                          title="Delete record"
                        >
                          <Trash2 size={13} />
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
