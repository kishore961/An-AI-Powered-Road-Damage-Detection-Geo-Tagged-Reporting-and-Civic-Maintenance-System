import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FilePlus2, Inbox, MapPin, RefreshCw, Search } from 'lucide-react';
import { fetchMyReports } from '../../api/reports';
import { REPORT_STATUS_OPTIONS } from '../../api/map';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

const STATUS_META = {
  submitted: { variant: 'navy', label: 'Submitted' },
  under_review: { variant: 'amber', label: 'Under Review' },
  verified: { variant: 'teal', label: 'Verified' },
  in_progress: { variant: 'teal', label: 'In Progress' },
  resolved: { variant: 'green', label: 'Resolved' },
  rejected: { variant: 'red', label: 'Rejected' },
};

const SEV_META = {
  low: 'green',
  medium: 'amber',
  high: 'red',
  critical: 'red',
  unknown: 'navy',
};

export default function MyReportsPage() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchMyReports({ search, status: statusFilter });
      setData(res);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load your road reports.'));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const items = data?.items || [];

  return (
    <DashboardLayout
      mode="user"
      title="My Road Reports"
      subtitle="Search, filter, and track every complaint you submitted"
    >
      <div className="rc-card p-3 mb-4">
        <div className="row g-2 align-items-center">
          <div className="col-md-5">
            <div className="input-group input-group-sm">
              <span className="input-group-text bg-white">
                <Search size={14} />
              </span>
              <input
                type="text"
                className="form-control"
                placeholder="Search by code, title, or address…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
          <div className="col-md-3">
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
          <div className="col-md-4 d-flex justify-content-md-end gap-2">
            <button
              type="button"
              onClick={loadReports}
              className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={14} /> Refresh
            </button>
            <Link
              to="/submit-complaint"
              className="btn btn-sm btn-rc-primary d-inline-flex align-items-center gap-1"
            >
              <FilePlus2 size={14} /> New Complaint
            </Link>
          </div>
        </div>
      </div>

      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Loading your reports…</p>
        </div>
      )}

      {!loading && error && (
        <div className="rc-card p-4">
          <ErrorAlert message={error} className="mb-3" />
          <button type="button" onClick={loadReports} className="btn btn-rc-outline btn-sm">
            Retry
          </button>
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <div className="rc-card p-5 text-center">
          <span className="rc-icon-tile rc-icon-teal mx-auto mb-3">
            <Inbox size={24} />
          </span>
          <h6 className="fw-bold mb-1">No Matching Reports Found</h6>
          <p className="small text-muted mb-3">
            {search || statusFilter
              ? 'Try clearing your search or status filter.'
              : 'Submit your first geo-tagged road damage complaint to track repairs here.'}
          </p>
          <Link to="/submit-complaint" className="btn btn-rc-primary btn-sm">
            Submit Complaint
          </Link>
        </div>
      )}

      {!loading && !error && items.length > 0 && (
        <div className="rc-card p-0 overflow-hidden">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th>Photo</th>
                  <th>Report</th>
                  <th>GPS</th>
                  <th>AI Status</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Submitted</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {items.map((r) => {
                  const st = STATUS_META[r.status] || { variant: 'navy', label: r.status };
                  return (
                    <tr key={r.id}>
                      <td style={{ width: 68 }}>
                        <img
                          src={r.image_url}
                          alt={r.title}
                          className="rounded border"
                          style={{ width: 52, height: 40, objectFit: 'cover' }}
                        />
                      </td>
                      <td>
                        <div className="font-monospace text-muted" style={{ fontSize: '0.72rem' }}>
                          {r.report_code}
                        </div>
                        <div className="fw-semibold">{r.title}</div>
                      </td>
                      <td>
                        {r.latitude !== null ? (
                          <span className="d-inline-flex align-items-center gap-1 text-success">
                            <MapPin size={13} /> Tagged
                          </span>
                        ) : (
                          <span className="text-muted">Unavailable</span>
                        )}
                      </td>
                      <td>
                        <StatusBadge variant={r.ai_status === 'completed' ? 'green' : 'amber'}>
                          {r.ai_status}
                        </StatusBadge>
                      </td>
                      <td>
                        <StatusBadge variant={SEV_META[r.overall_severity] || 'navy'}>
                          {r.overall_severity}
                        </StatusBadge>
                      </td>
                      <td>
                        <StatusBadge variant={st.variant}>{st.label}</StatusBadge>
                      </td>
                      <td className="text-muted">
                        {new Date(r.created_at).toLocaleDateString()}
                      </td>
                      <td className="text-end">
                        <Link to={`/reports/${r.id}`} className="btn btn-sm btn-rc-outline">
                          Details
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
