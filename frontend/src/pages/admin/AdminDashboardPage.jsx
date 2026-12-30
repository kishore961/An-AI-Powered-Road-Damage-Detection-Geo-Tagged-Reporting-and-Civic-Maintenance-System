import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ClipboardList,
  RefreshCw,
  ShieldCheck,
  Users,
  Wrench,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchAdminOverview } from '../../api/admin';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import StatusBadge from '../../components/common/StatusBadge';
import ErrorAlert from '../../components/common/ErrorAlert';

const STATUS_BADGE = {
  submitted: 'navy',
  under_review: 'amber',
  verified: 'teal',
  in_progress: 'teal',
  resolved: 'green',
  rejected: 'red',
};

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchAdminOverview();
      setOverview(data);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load administrator overview.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  return (
    <DashboardLayout
      mode="admin"
      title="Administrator Dashboard"
      subtitle={`Signed in as ${user?.full_name || 'Admin'} — live PostgreSQL metrics`}
    >
      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Loading live municipal overview…</p>
        </div>
      )}

      {!loading && error && (
        <div className="rc-card p-4">
          <ErrorAlert message={error} className="mb-3" />
          <button type="button" onClick={loadOverview} className="btn btn-rc-outline btn-sm">
            Retry
          </button>
        </div>
      )}

      {!loading && !error && overview && (
        <>
          <div className="d-flex justify-content-end mb-3">
            <button
              type="button"
              onClick={loadOverview}
              className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>

          {/* KPI Cards */}
          <div className="row g-3 mb-4">
            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Total Users</span>
                  <span className="rc-icon-tile rc-icon-navy" style={{ width: 36, height: 36 }}>
                    <Users size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{overview.total_users}</div>
                <div className="small text-muted">
                  {overview.active_users} active · {overview.total_admins} admin
                </div>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Road Reports</span>
                  <span className="rc-icon-tile rc-icon-teal" style={{ width: 36, height: 36 }}>
                    <ClipboardList size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{overview.total_reports}</div>
                <div className="small text-muted">
                  {overview.reports_by_status?.submitted || 0} submitted ·{' '}
                  {overview.reports_by_status?.resolved || 0} resolved
                </div>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Maintenance Orders</span>
                  <span className="rc-icon-tile rc-icon-green" style={{ width: 36, height: 36 }}>
                    <Wrench size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{overview.total_maintenance_records}</div>
                <div className="small text-muted">
                  {overview.maintenance_by_status?.completed || 0} completed
                </div>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Audit Trail</span>
                  <span className="rc-icon-tile rc-icon-amber" style={{ width: 36, height: 36 }}>
                    <ShieldCheck size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{overview.recent_logs.length}</div>
                <span className="small text-muted">Recent immutable logs</span>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="d-flex flex-wrap gap-2 mb-4">
            <Link to="/admin/users" className="btn btn-sm btn-rc-navy">Manage Users</Link>
            <Link to="/admin/complaints" className="btn btn-sm btn-rc-primary">Verify Complaints</Link>
            <Link to="/admin/maintenance" className="btn btn-sm btn-rc-outline">Maintenance Orders</Link>
            <Link to="/admin/ai-monitoring" className="btn btn-sm btn-light border">AI Monitoring</Link>
            <Link to="/admin/map" className="btn btn-sm btn-light border">All Damage Map</Link>
          </div>

          <div className="row g-4">
            {/* Recent Reports */}
            <div className="col-lg-7">
              <div className="rc-card p-4 h-100">
                <div className="d-flex justify-content-between align-items-center mb-3">
                  <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                    Recent Complaints
                  </h6>
                  <Link to="/admin/complaints" className="small fw-semibold text-decoration-none">
                    View All
                  </Link>
                </div>
                {overview.recent_reports.length === 0 ? (
                  <p className="small text-muted mb-0">No road damage reports submitted yet.</p>
                ) : (
                  <div className="table-responsive">
                    <table className="table table-sm table-hover align-middle small mb-0">
                      <thead className="table-light">
                        <tr>
                          <th>Code</th>
                          <th>Title</th>
                          <th>Reporter</th>
                          <th>Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {overview.recent_reports.map((r) => (
                          <tr key={r.id}>
                            <td className="font-monospace fw-semibold">
                              <Link to={`/reports/${r.id}`} className="text-decoration-none">
                                {r.report_code}
                              </Link>
                            </td>
                            <td>{r.title}</td>
                            <td className="text-muted">{r.reporter_name}</td>
                            <td>
                              <StatusBadge variant={STATUS_BADGE[r.status] || 'navy'}>
                                {r.status.replace(/_/g, ' ')}
                              </StatusBadge>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>

            {/* Immutable Audit Logs */}
            <div className="col-lg-5">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3 d-flex align-items-center gap-2" style={{ color: 'var(--rc-navy)' }}>
                  <Activity size={18} />
                  Recent Admin Audit Logs
                </h6>
                {overview.recent_logs.length === 0 ? (
                  <p className="small text-muted mb-0">No admin actions recorded yet.</p>
                ) : (
                  <div className="d-flex flex-column gap-2 small" style={{ maxHeight: 340, overflowY: 'auto' }}>
                    {overview.recent_logs.map((log) => (
                      <div key={log.id} className="p-2 px-3 rounded-3 bg-light border">
                        <div className="d-flex justify-content-between align-items-center">
                          <span className="fw-semibold font-monospace">{log.action}</span>
                          <span className="text-muted" style={{ fontSize: '0.72rem' }}>
                            {new Date(log.created_at).toLocaleString()}
                          </span>
                        </div>
                        <div className="text-muted">
                          {log.admin_name} · {log.entity_type}
                          {log.entity_id ? ` #${log.entity_id}` : ''}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
