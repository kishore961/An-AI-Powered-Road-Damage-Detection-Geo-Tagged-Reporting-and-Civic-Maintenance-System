import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  FilePlus2,
  Inbox,
  RefreshCw,
  User,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchMyDashboard } from '../../api/users';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

const STATUS_BADGE_MAP = {
  submitted: { variant: 'navy', label: 'Submitted' },
  under_review: { variant: 'amber', label: 'Under Review' },
  verified: { variant: 'teal', label: 'Verified' },
  in_progress: { variant: 'teal', label: 'In Progress' },
  resolved: { variant: 'green', label: 'Resolved' },
  rejected: { variant: 'red', label: 'Rejected' },
};

const SEVERITY_BADGE_MAP = {
  low: 'green',
  medium: 'amber',
  high: 'red',
  critical: 'red',
  unknown: 'navy',
};

function formatDate(isoString) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleDateString();
}

export default function UserDashboardPage() {
  const { user, updateUserState } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchMyDashboard();
      setDashboard(data);
      if (data?.profile) {
        updateUserState(data.profile);
      }
    } catch (err) {
      setError(extractApiError(err, 'Failed to load your dashboard data.'));
    } finally {
      setLoading(false);
    }
  }, [updateUserState]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const profile = dashboard?.profile || user;
  const breakdown = dashboard?.status_breakdown;
  const recentReports = dashboard?.recent_reports || [];

  return (
    <DashboardLayout
      mode="user"
      title={`Welcome, ${profile?.full_name || 'Citizen'}`}
      subtitle="Your personal road reports and account overview"
    >
      {/* Loading State */}
      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Loading your real dashboard data from PostgreSQL…</p>
        </div>
      )}

      {/* Error State */}
      {!loading && error && (
        <div className="rc-card p-4">
          <ErrorAlert message={error} className="mb-3" />
          <button
            type="button"
            onClick={loadDashboard}
            className="btn btn-rc-outline d-inline-flex align-items-center gap-2"
          >
            <RefreshCw size={16} />
            Retry
          </button>
        </div>
      )}

      {/* Loaded Real Data */}
      {!loading && !error && dashboard && (
        <>
          {/* Stat Cards */}
          <div className="row g-3 mb-4">
            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Total Reports</span>
                  <span className="rc-icon-tile rc-icon-navy" style={{ width: 36, height: 36 }}>
                    <ClipboardList size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{dashboard.total_reports}</div>
                <span className="small text-muted">Submitted by your account</span>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Active Reports</span>
                  <span className="rc-icon-tile rc-icon-amber" style={{ width: 36, height: 36 }}>
                    <Clock size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{dashboard.active_reports}</div>
                <span className="small text-muted">Open or in repair</span>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Resolved Reports</span>
                  <span className="rc-icon-tile rc-icon-green" style={{ width: 36, height: 36 }}>
                    <CheckCircle2 size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{dashboard.resolved_reports}</div>
                <span className="small text-muted">Completed civic repairs</span>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted fw-medium">Profile Completion</span>
                  <span className="rc-icon-tile rc-icon-teal" style={{ width: 36, height: 36 }}>
                    <User size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3 mb-1">{dashboard.profile_completion_percent}%</div>
                <Link
                  to="/profile"
                  className="small fw-semibold text-decoration-none"
                  style={{ color: 'var(--rc-teal-dark)' }}
                >
                  {dashboard.missing_profile_fields.length > 0
                    ? `Add ${dashboard.missing_profile_fields.join(', ')}`
                    : 'View / Edit Profile'}
                </Link>
              </div>
            </div>
          </div>

          {/* Account Summary + Status Breakdown */}
          <div className="row g-4 mb-4">
            <div className="col-lg-5">
              <div className="rc-card p-4 h-100">
                <div className="d-flex justify-content-between align-items-center mb-3">
                  <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                    My Account
                  </h6>
                  <Link to="/profile" className="btn btn-sm btn-rc-outline">
                    Edit Profile
                  </Link>
                </div>
                <div className="d-flex flex-column gap-2 small">
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">Full Name</span>
                    <span className="fw-semibold">{profile?.full_name}</span>
                  </div>
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">Email</span>
                    <span className="fw-semibold text-break ms-2">{profile?.email}</span>
                  </div>
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">Phone</span>
                    <span className="fw-semibold">{profile?.phone || 'Not set'}</span>
                  </div>
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">City</span>
                    <span className="fw-semibold">{profile?.city || 'Not set'}</span>
                  </div>
                  <div className="d-flex justify-content-between align-items-center pt-1">
                    <span className="text-muted">Role</span>
                    <StatusBadge variant="teal">{profile?.role}</StatusBadge>
                  </div>
                </div>
              </div>
            </div>

            <div className="col-lg-7">
              <div className="rc-card p-4 h-100">
                <div className="d-flex justify-content-between align-items-center mb-3">
                  <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                    Report Status Breakdown
                  </h6>
                  <button
                    type="button"
                    onClick={loadDashboard}
                    className="btn btn-sm btn-light border d-inline-flex align-items-center gap-1"
                  >
                    <RefreshCw size={14} />
                    Refresh
                  </button>
                </div>
                <div className="row g-2">
                  {[
                    ['Submitted', breakdown?.submitted ?? 0, 'navy'],
                    ['Under Review', breakdown?.under_review ?? 0, 'amber'],
                    ['Verified', breakdown?.verified ?? 0, 'teal'],
                    ['In Progress', breakdown?.in_progress ?? 0, 'teal'],
                    ['Resolved', breakdown?.resolved ?? 0, 'green'],
                    ['Rejected', breakdown?.rejected ?? 0, 'red'],
                  ].map(([label, count, variant]) => (
                    <div className="col-6 col-sm-4" key={label}>
                      <div className="p-3 rounded-3 bg-light border text-center">
                        <div className="fw-bold fs-4">{count}</div>
                        <StatusBadge variant={variant}>{label}</StatusBadge>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Recent Road Reports (Real DB rows or honest empty state) */}
          <div className="rc-card p-4">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                Recent Road Reports
              </h6>
              <div className="d-flex gap-2 align-items-center">
                <StatusBadge variant="navy">Latest {recentReports.length} of {dashboard.total_reports}</StatusBadge>
                <Link to="/submit-complaint" className="btn btn-sm btn-rc-primary">
                  + Submit Complaint
                </Link>
              </div>
            </div>

            {recentReports.length === 0 ? (
              <div className="text-center py-5 px-3 rounded-4 bg-light border border-dashed">
                <span className="rc-icon-tile rc-icon-teal mx-auto mb-3">
                  <Inbox size={24} />
                </span>
                <h6 className="fw-bold mb-1" style={{ color: 'var(--rc-navy)' }}>
                  No Road Reports Submitted Yet
                </h6>
                <p className="small text-muted mx-auto mb-3" style={{ maxWidth: 460 }}>
                  Submit your first road damage complaint with a photo and optional real GPS coordinates.
                </p>
                <Link
                  to="/submit-complaint"
                  className="btn btn-rc-primary btn-sm d-inline-flex align-items-center gap-2"
                >
                  <FilePlus2 size={16} />
                  <span>Submit Road Complaint</span>
                </Link>
              </div>
            ) : (
              <div className="table-responsive">
                <table className="table table-hover align-middle mb-0 small">
                  <thead className="table-light">
                    <tr>
                      <th>Code</th>
                      <th>Title</th>
                      <th>Status</th>
                      <th>Severity</th>
                      <th>AI Status</th>
                      <th>Submitted</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentReports.map((report) => {
                      const statusMeta = STATUS_BADGE_MAP[report.status] || {
                        variant: 'navy',
                        label: report.status,
                      };
                      return (
                        <tr key={report.id}>
                          <td className="fw-semibold font-monospace">{report.report_code}</td>
                          <td>
                            <div className="fw-semibold">{report.title}</div>
                            {report.location_address && (
                              <div className="text-muted">{report.location_address}</div>
                            )}
                          </td>
                          <td>
                            <StatusBadge variant={statusMeta.variant}>
                              {statusMeta.label}
                            </StatusBadge>
                          </td>
                          <td>
                            <StatusBadge variant={SEVERITY_BADGE_MAP[report.overall_severity] || 'navy'}>
                              {report.overall_severity}
                            </StatusBadge>
                          </td>
                          <td className="text-muted text-capitalize">
                            {report.ai_status.replace(/_/g, ' ')}
                          </td>
                          <td className="text-muted">{formatDate(report.created_at)}</td>
                          <td className="text-end">
                            <Link to={`/reports/${report.id}`} className="btn btn-sm btn-rc-outline">
                              View
                            </Link>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
