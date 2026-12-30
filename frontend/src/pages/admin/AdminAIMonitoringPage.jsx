import { useCallback, useEffect, useState } from 'react';
import { Activity, AlertTriangle, CheckCircle2, Cpu, Database, RefreshCw } from 'lucide-react';
import { fetchAdminAiMonitoring } from '../../api/ai';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

export default function AdminAIMonitoringPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadMonitoring = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchAdminAiMonitoring();
      setData(res);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load AI monitoring telemetry.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMonitoring();
  }, [loadMonitoring]);

  const modelReady = data?.model_status?.model_status === 'ready';

  return (
    <DashboardLayout
      mode="admin"
      title="AI Monitoring"
      subtitle="Live YOLOv8 model readiness & PostgreSQL detection statistics"
    >
      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Loading live AI monitoring data…</p>
        </div>
      )}

      {!loading && error && (
        <div className="rc-card p-4">
          <ErrorAlert message={error} className="mb-3" />
          <button
            type="button"
            onClick={loadMonitoring}
            className="btn btn-rc-outline d-inline-flex align-items-center gap-2"
          >
            <RefreshCw size={16} />
            Retry
          </button>
        </div>
      )}

      {!loading && !error && data && (
        <>
          <div
            className={`alert ${
              modelReady ? 'alert-success' : 'alert-warning'
            } d-flex flex-wrap align-items-start justify-content-between gap-2 rounded-3 mb-4`}
          >
            <div className="d-flex gap-2 small">
              {modelReady ? (
                <CheckCircle2 size={18} className="flex-shrink-0 mt-1" />
              ) : (
                <AlertTriangle size={18} className="flex-shrink-0 mt-1" />
              )}
              <div>
                <div className="fw-semibold">
                  Model Status: <code>{data.model_status.model_status}</code> (
                  <code>{data.model_status.weights_path}</code>)
                </div>
                <div>{data.model_status.message}</div>
              </div>
            </div>
            <button
              type="button"
              onClick={loadMonitoring}
              className="btn btn-sm btn-light border d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={14} />
              Refresh
            </button>
          </div>

          {/* Summary KPI Cards */}
          <div className="row g-3 mb-4">
            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">OpenCV Engine</span>
                  <span className="rc-icon-tile rc-icon-green" style={{ width: 36, height: 36 }}>
                    <Cpu size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-4">
                  {data.model_status.opencv_available
                    ? `v${data.model_status.opencv_version}`
                    : 'Unavailable'}
                </div>
                <span className="small text-muted">Preprocessing &amp; annotation</span>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Total Reports</span>
                  <span className="rc-icon-tile rc-icon-navy" style={{ width: 36, height: 36 }}>
                    <Database size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-4">{data.total_reports}</div>
                <span className="small text-muted">In PostgreSQL</span>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Total Detections</span>
                  <span className="rc-icon-tile rc-icon-teal" style={{ width: 36, height: 36 }}>
                    <Activity size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-4">{data.total_detections}</div>
                <span className="small text-muted">Bounding boxes stored</span>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Avg Confidence</span>
                  <span className="rc-icon-tile rc-icon-amber" style={{ width: 36, height: 36 }}>
                    <Activity size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-4">
                  {data.avg_confidence_score !== null
                    ? `${(data.avg_confidence_score * 100).toFixed(1)}%`
                    : '—'}
                </div>
                <span className="small text-muted">Separate from severity</span>
              </div>
            </div>
          </div>

          {/* Breakdowns */}
          <div className="row g-4 mb-4">
            <div className="col-md-4">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Reports by AI Status
                </h6>
                {Object.keys(data.reports_by_ai_status).length === 0 ? (
                  <p className="small text-muted mb-0">No reports recorded yet.</p>
                ) : (
                  <div className="d-flex flex-column gap-2 small">
                    {Object.entries(data.reports_by_ai_status).map(([key, count]) => (
                      <div key={key} className="d-flex justify-content-between border-bottom pb-2">
                        <span className="text-capitalize">{key.replace(/_/g, ' ')}</span>
                        <span className="fw-bold">{count}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="col-md-4">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Detections by Damage Type
                </h6>
                {Object.keys(data.detections_by_type).length === 0 ? (
                  <p className="small text-muted mb-0">No YOLOv8 detections stored yet.</p>
                ) : (
                  <div className="d-flex flex-column gap-2 small">
                    {Object.entries(data.detections_by_type).map(([key, count]) => (
                      <div key={key} className="d-flex justify-content-between border-bottom pb-2">
                        <span className="text-capitalize">{key.replace(/_/g, ' ')}</span>
                        <span className="fw-bold">{count}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="col-md-4">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Detections by Physical Severity
                </h6>
                {Object.keys(data.detections_by_severity).length === 0 ? (
                  <p className="small text-muted mb-0">No severity records stored yet.</p>
                ) : (
                  <div className="d-flex flex-column gap-2 small">
                    {Object.entries(data.detections_by_severity).map(([key, count]) => (
                      <div key={key} className="d-flex justify-content-between border-bottom pb-2">
                        <span className="text-capitalize">{key}</span>
                        <span className="fw-bold">{count}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Recent Reports */}
          <div className="rc-card p-4">
            <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
              Recent Reports (AI Processing State)
            </h6>
            {data.recent_reports.length === 0 ? (
              <p className="small text-muted mb-0">No reports in database yet.</p>
            ) : (
              <div className="table-responsive">
                <table className="table table-hover align-middle small mb-0">
                  <thead className="table-light">
                    <tr>
                      <th>Code</th>
                      <th>Title</th>
                      <th>AI Status</th>
                      <th>Overall Severity</th>
                      <th>Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_reports.map((r) => (
                      <tr key={r.id}>
                        <td className="font-monospace fw-semibold">{r.report_code}</td>
                        <td>{r.title}</td>
                        <td>
                          <StatusBadge
                            variant={
                              r.ai_status === 'completed'
                                ? 'green'
                                : r.ai_status === 'missing_weights'
                                ? 'amber'
                                : 'navy'
                            }
                          >
                            {r.ai_status}
                          </StatusBadge>
                        </td>
                        <td className="text-capitalize">{r.overall_severity}</td>
                        <td className="text-muted">{r.ai_notes || '—'}</td>
                      </tr>
                    ))}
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
