import { useCallback, useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BarChart3, CheckCircle2, Download, MapPin, RefreshCw, Wrench } from 'lucide-react';
import { downloadReportsCsv, fetchAnalyticsSummary } from '../../api/analytics';
import { REPORT_STATUS_OPTIONS } from '../../api/map';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';

const CHART_COLORS = ['#0b1f3a', '#0d9488', '#10b981', '#d97706', '#0284c7', '#dc2626'];

function EmptyChart({ message = 'No records in PostgreSQL yet.' }) {
  return (
    <div
      className="d-flex align-items-center justify-content-center bg-light rounded-3 border small text-muted text-center p-4"
      style={{ height: 260 }}
    >
      {message}
    </div>
  );
}

export default function AdminAnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [exportStatus, setExportStatus] = useState('');
  const [exporting, setExporting] = useState(false);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetchAnalyticsSummary();
      setData(res);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load analytics data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleExport = async () => {
    setExporting(true);
    setError('');
    try {
      await downloadReportsCsv(exportStatus);
    } catch (err) {
      setError(extractApiError(err, 'CSV export failed.'));
    } finally {
      setExporting(false);
    }
  };

  return (
    <DashboardLayout
      mode="admin"
      title="Analytics & Reports"
      subtitle="Live PostgreSQL visualizations and audited CSV report export"
    >
      {/* Toolbar */}
      <div className="rc-card p-3 mb-4">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
          <div className="d-flex flex-wrap gap-2 align-items-center">
            <select
              className="form-select form-select-sm"
              style={{ minWidth: 180 }}
              value={exportStatus}
              onChange={(e) => setExportStatus(e.target.value)}
            >
              {REPORT_STATUS_OPTIONS.map((o) => (
                <option key={o.value || 'all'} value={o.value}>
                  CSV: {o.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={handleExport}
              disabled={exporting}
              className="btn btn-sm btn-rc-primary d-inline-flex align-items-center gap-1"
            >
              <Download size={14} /> {exporting ? 'Exporting…' : 'Export CSV'}
            </button>
          </div>
          <button
            type="button"
            onClick={loadAnalytics}
            className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Aggregating real PostgreSQL metrics…</p>
        </div>
      )}

      {!loading && error && <ErrorAlert message={error} className="mb-4" />}

      {!loading && data && (
        <>
          {/* KPI Strip */}
          <div className="row g-3 mb-4">
            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Total Reports</span>
                  <span className="rc-icon-tile rc-icon-navy" style={{ width: 36, height: 36 }}>
                    <BarChart3 size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3">{data.total_reports}</div>
                <div className="small text-muted">{data.total_users} registered users</div>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Resolution Rate</span>
                  <span className="rc-icon-tile rc-icon-green" style={{ width: 36, height: 36 }}>
                    <CheckCircle2 size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3">{data.resolution_rate_percent}%</div>
                <div className="small text-muted">{data.resolved_reports} resolved</div>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Geo-Tagged Rate</span>
                  <span className="rc-icon-tile rc-icon-teal" style={{ width: 36, height: 36 }}>
                    <MapPin size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-3">{data.geo_tag_rate_percent}%</div>
                <div className="small text-muted">{data.geo_tagged_reports} with real GPS</div>
              </div>
            </div>

            <div className="col-sm-6 col-xl-3">
              <div className="rc-card p-3 h-100">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className="small text-muted">Repair Spend (Act / Est)</span>
                  <span className="rc-icon-tile rc-icon-amber" style={{ width: 36, height: 36 }}>
                    <Wrench size={18} />
                  </span>
                </div>
                <div className="fw-bold fs-5">
                  {data.total_actual_cost.toFixed(2)} / {data.total_estimated_cost.toFixed(2)}
                </div>
                <div className="small text-muted">{data.total_maintenance_records} work orders</div>
              </div>
            </div>
          </div>

          {/* Charts Grid */}
          <div className="row g-4">
            <div className="col-lg-6">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Reports by Workflow Status
                </h6>
                {data.reports_by_status.length === 0 ? (
                  <EmptyChart message="No reports submitted yet. Submit a report to populate this chart." />
                ) : (
                  <div style={{ width: '100%', height: 260 }}>
                    <ResponsiveContainer>
                      <BarChart data={data.reports_by_status}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Bar dataKey="count" fill="#0d9488" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>

            <div className="col-lg-6">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Reports by Physical Severity
                </h6>
                {data.reports_by_severity.length === 0 ? (
                  <EmptyChart message="No severity classifications recorded yet." />
                ) : (
                  <div style={{ width: '100%', height: 260 }}>
                    <ResponsiveContainer>
                      <PieChart>
                        <Pie
                          data={data.reports_by_severity}
                          dataKey="count"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={52}
                          outerRadius={90}
                          label
                        >
                          {data.reports_by_severity.map((entry, idx) => (
                            <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>

            <div className="col-lg-6">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Reports Over Time
                </h6>
                {data.reports_over_time.length === 0 ? (
                  <EmptyChart message="No report history exists yet." />
                ) : (
                  <div style={{ width: '100%', height: 260 }}>
                    <ResponsiveContainer>
                      <AreaChart data={data.reports_over_time}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Area
                          type="monotone"
                          dataKey="count"
                          stroke="#0b1f3a"
                          fill="#0d9488"
                          fillOpacity={0.25}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>

            <div className="col-lg-6">
              <div className="rc-card p-4 h-100">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  Maintenance Work Orders by Status
                </h6>
                {data.maintenance_by_status.length === 0 ? (
                  <EmptyChart message="No maintenance work orders created yet." />
                ) : (
                  <div style={{ width: '100%', height: 260 }}>
                    <ResponsiveContainer>
                      <BarChart data={data.maintenance_by_status}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Bar dataKey="count" fill="#10b981" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>

            <div className="col-12">
              <div className="rc-card p-4">
                <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
                  AI Detections by Damage Type
                </h6>
                {data.detections_by_type.length === 0 ? (
                  <EmptyChart message="No YOLOv8 bounding-box detections recorded yet (trained road_damage_yolov8.pt weights are not loaded)." />
                ) : (
                  <div style={{ width: '100%', height: 260 }}>
                    <ResponsiveContainer>
                      <BarChart data={data.detections_by_type}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Bar dataKey="count" fill="#0b1f3a" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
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
