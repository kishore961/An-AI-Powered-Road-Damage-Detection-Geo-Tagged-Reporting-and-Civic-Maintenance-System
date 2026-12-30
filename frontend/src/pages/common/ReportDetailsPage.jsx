import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MapContainer, Marker, TileLayer } from 'react-leaflet';
import {
  ArrowLeft,
  CheckCircle2,
  Edit3,
  MapPin,
  RefreshCw,
  Save,
  Wrench,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchReportDetail, updateMyReport } from '../../api/reports';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';
import { createStatusMarkerIcon } from '../../components/map/markerIcons';

const STATUS_META = {
  submitted: { variant: 'navy', label: 'Submitted' },
  under_review: { variant: 'amber', label: 'Under Review' },
  verified: { variant: 'teal', label: 'Verified' },
  in_progress: { variant: 'teal', label: 'In Progress' },
  resolved: { variant: 'green', label: 'Resolved' },
  rejected: { variant: 'red', label: 'Rejected' },
};

const SEV_BADGE = {
  low: 'green',
  medium: 'amber',
  high: 'red',
  critical: 'red',
  unknown: 'navy',
};

function fmtDateTime(val) {
  if (!val) return '—';
  const d = new Date(val);
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString();
}

export default function ReportDetailsPage() {
  const { id } = useParams();
  const { user, isAdmin } = useAuth();

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({
    title: '',
    description: '',
    location_address: '',
    landmark: '',
  });
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const [saveSuccess, setSaveSuccess] = useState('');

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchReportDetail(id);
      setReport(data);
      setEditForm({
        title: data.title || '',
        description: data.description || '',
        location_address: data.location_address || '',
        landmark: data.landmark || '',
      });
    } catch (err) {
      setError(extractApiError(err, 'Failed to load report details.'));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaveError('');
    setSaveSuccess('');
    try {
      const updated = await updateMyReport(id, {
        title: editForm.title.trim(),
        description: editForm.description.trim() || null,
        location_address: editForm.location_address.trim() || null,
        landmark: editForm.landmark.trim() || null,
      });
      setReport(updated);
      setEditing(false);
      setSaveSuccess('Complaint details updated.');
    } catch (err) {
      setSaveError(extractApiError(err, 'Could not save edits.'));
    } finally {
      setSaving(false);
    }
  };

  const canOwnerEdit = report && report.user_id === user?.id && report.status === 'submitted';

  return (
    <DashboardLayout
      mode={isAdmin ? 'admin' : 'user'}
      title={report ? report.report_code : 'Report Details'}
      subtitle={report ? report.title : 'Loading complaint record…'}
    >
      <div className="d-flex justify-content-between align-items-center mb-3">
        <Link
          to={isAdmin ? '/admin/dashboard' : '/my-reports'}
          className="btn btn-sm btn-light border d-inline-flex align-items-center gap-1"
        >
          <ArrowLeft size={14} /> Back
        </Link>
        <button
          type="button"
          onClick={loadDetail}
          className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Loading report details…</p>
        </div>
      )}

      {!loading && error && (
        <div className="rc-card p-4">
          <ErrorAlert message={error} className="mb-0" />
        </div>
      )}

      {!loading && !error && report && (
        <div className="row g-4">
          {/* Main Left Column */}
          <div className="col-lg-7">
            <div className="rc-card p-4 mb-4">
              <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
                <div className="d-flex flex-wrap gap-2">
                  <StatusBadge variant={STATUS_META[report.status]?.variant || 'navy'}>
                    {STATUS_META[report.status]?.label || report.status}
                  </StatusBadge>
                  <StatusBadge variant={SEV_BADGE[report.overall_severity] || 'navy'}>
                    Severity: {report.overall_severity}
                  </StatusBadge>
                  <StatusBadge variant={report.ai_status === 'completed' ? 'green' : 'amber'}>
                    AI: {report.ai_status}
                  </StatusBadge>
                </div>
                {canOwnerEdit && !editing && (
                  <button
                    type="button"
                    className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
                    onClick={() => setEditing(true)}
                  >
                    <Edit3 size={14} /> Edit Details
                  </button>
                )}
              </div>

              {saveSuccess && (
                <div className="alert alert-success small d-flex align-items-center gap-2 rounded-3">
                  <CheckCircle2 size={16} /> {saveSuccess}
                </div>
              )}
              <ErrorAlert message={saveError} className="mb-3" />

              {editing ? (
                <form onSubmit={handleSaveEdit} className="d-flex flex-column gap-3 mb-3">
                  <input
                    type="text"
                    required
                    minLength={3}
                    className="form-control"
                    value={editForm.title}
                    onChange={(e) => setEditForm((p) => ({ ...p, title: e.target.value }))}
                  />
                  <textarea
                    rows={3}
                    className="form-control"
                    placeholder="Description"
                    value={editForm.description}
                    onChange={(e) => setEditForm((p) => ({ ...p, description: e.target.value }))}
                  />
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Street / area address"
                    value={editForm.location_address}
                    onChange={(e) =>
                      setEditForm((p) => ({ ...p, location_address: e.target.value }))
                    }
                  />
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Landmark"
                    value={editForm.landmark}
                    onChange={(e) => setEditForm((p) => ({ ...p, landmark: e.target.value }))}
                  />
                  <div className="d-flex gap-2">
                    <button type="submit" disabled={saving} className="btn btn-sm btn-rc-primary">
                      <Save size={14} className="me-1" /> {saving ? 'Saving…' : 'Save'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm btn-outline-secondary"
                      onClick={() => setEditing(false)}
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              ) : (
                <>
                  <h5 className="fw-bold mb-2">{report.title}</h5>
                  <p className="small text-muted mb-3">
                    {report.description || 'No description provided.'}
                  </p>
                </>
              )}

              {report.storage_notice && (
                <div className="alert alert-warning small rounded-3 mb-3">
                  {report.storage_notice}
                </div>
              )}

              <div className="row g-3">
                <div className={report.annotated_image_url ? 'col-md-6' : 'col-12'}>
                  <div className="small text-muted mb-1">
                    Original Photo ({report.storage_provider})
                  </div>
                  <img
                    src={report.image_url}
                    alt={report.title}
                    className="img-fluid rounded-3 border w-100"
                    style={{ maxHeight: 300, objectFit: 'contain', background: '#f8fafc' }}
                  />
                </div>
                {report.annotated_image_url && (
                  <div className="col-md-6">
                    <div className="small text-muted mb-1">AI Annotated Photo</div>
                    <img
                      src={report.annotated_image_url}
                      alt="Annotated road defect"
                      className="img-fluid rounded-3 border w-100"
                      style={{ maxHeight: 300, objectFit: 'contain', background: '#f8fafc' }}
                    />
                  </div>
                )}
              </div>
            </div>

            {/* AI Detections */}
            <div className="rc-card p-4">
              <h6 className="fw-bold mb-2" style={{ color: 'var(--rc-navy)' }}>
                AI Detection Results
              </h6>
              <p className="small text-muted mb-3">{report.ai_notes || 'No AI notes recorded.'}</p>

              {report.detections.length === 0 ? (
                <div className="p-3 rounded-3 bg-light border small text-muted">
                  No bounding-box detections stored for this report.
                </div>
              ) : (
                <div className="table-responsive">
                  <table className="table table-sm align-middle small mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>Class</th>
                        <th>Confidence</th>
                        <th>Severity</th>
                        <th>Score</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.detections.map((d) => (
                        <tr key={d.id}>
                          <td className="fw-semibold">{d.damage_type}</td>
                          <td>{(d.confidence_score * 100).toFixed(1)}%</td>
                          <td>
                            <StatusBadge variant={SEV_BADGE[d.severity] || 'navy'}>
                              {d.severity}
                            </StatusBadge>
                          </td>
                          <td>{d.severity_score ?? '—'} / 100</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          {/* Right Column: Location + Maintenance Timeline */}
          <div className="col-lg-5">
            <div className="rc-card p-4 mb-4">
              <h6 className="fw-bold mb-3 d-flex align-items-center gap-2" style={{ color: 'var(--rc-navy)' }}>
                <MapPin size={18} />
                Location Information
              </h6>
              <div className="small d-flex flex-column gap-2 mb-3">
                <div><strong>Address:</strong> {report.location_address || 'Not provided'}</div>
                <div><strong>Landmark:</strong> {report.landmark || 'Not provided'}</div>
                <div>
                  <strong>GPS Coordinates:</strong>{' '}
                  {report.latitude !== null
                    ? `${report.latitude.toFixed(6)}, ${report.longitude.toFixed(6)}`
                    : 'Unavailable (not captured)'}
                </div>
              </div>

              {report.latitude !== null && report.longitude !== null && (
                <div className="rounded-3 overflow-hidden border" style={{ height: 220 }}>
                  <MapContainer
                    center={[report.latitude, report.longitude]}
                    zoom={15}
                    style={{ height: '100%', width: '100%' }}
                    scrollWheelZoom={false}
                  >
                    <TileLayer
                      attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                      url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />
                    <Marker
                      position={[report.latitude, report.longitude]}
                      icon={createStatusMarkerIcon(report.status)}
                    />
                  </MapContainer>
                </div>
              )}
            </div>

            {/* Maintenance Timeline */}
            <div className="rc-card p-4">
              <h6 className="fw-bold mb-3 d-flex align-items-center gap-2" style={{ color: 'var(--rc-navy)' }}>
                <Wrench size={18} />
                Maintenance Timeline
              </h6>

              <div className="d-flex flex-column gap-3 small">
                <div className="p-3 rounded-3 bg-light border">
                  <div className="fw-semibold">Complaint Submitted</div>
                  <div className="text-muted">{fmtDateTime(report.created_at)}</div>
                </div>

                {report.verified_at && (
                  <div className="p-3 rounded-3 bg-light border">
                    <div className="fw-semibold">Verified by Municipality</div>
                    <div className="text-muted">{fmtDateTime(report.verified_at)}</div>
                  </div>
                )}

                {report.maintenance_timeline.length === 0 ? (
                  <div className="p-3 rounded-3 bg-light border text-muted">
                    No maintenance work orders have been scheduled yet.
                  </div>
                ) : (
                  report.maintenance_timeline.map((m) => (
                    <div key={m.id} className="p-3 rounded-3 bg-light border">
                      <div className="d-flex justify-content-between align-items-center mb-1">
                        <span className="fw-semibold text-capitalize">
                          {m.maintenance_type.replace(/_/g, ' ')}
                        </span>
                        <StatusBadge variant={m.status === 'completed' ? 'green' : 'teal'}>
                          {m.status.replace(/_/g, ' ')}
                        </StatusBadge>
                      </div>
                      {m.contractor_name && (
                        <div className="text-muted">Contractor: {m.contractor_name}</div>
                      )}
                      {m.description && <div className="mt-1">{m.description}</div>}
                      {m.scheduled_date && (
                        <div className="text-muted mt-1">Scheduled: {m.scheduled_date}</div>
                      )}
                      {m.completion_notes && (
                        <div className="text-success mt-1">Note: {m.completion_notes}</div>
                      )}
                    </div>
                  ))
                )}

                {report.admin_notes && (
                  <div className="p-3 rounded-3 border border-info-subtle bg-info-subtle">
                    <div className="fw-semibold mb-1">Admin Notes</div>
                    <div>{report.admin_notes}</div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
