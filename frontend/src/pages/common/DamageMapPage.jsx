import { useCallback, useEffect, useMemo, useState } from 'react';
import { Circle, MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import { Crosshair, Filter, Info, MapPin, Navigation, RefreshCw, XCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchMapLocations, REPORT_STATUS_OPTIONS } from '../../api/map';
import { extractApiError } from '../../api/client';
import { useGeolocation } from '../../hooks/useGeolocation';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';
import { createStatusMarkerIcon, createUserGpsIcon } from '../../components/map/markerIcons';

const STATUS_BADGE = {
  submitted: { variant: 'navy', label: 'Submitted' },
  under_review: { variant: 'amber', label: 'Under Review' },
  verified: { variant: 'teal', label: 'Verified' },
  in_progress: { variant: 'teal', label: 'In Progress' },
  resolved: { variant: 'green', label: 'Resolved' },
  rejected: { variant: 'red', label: 'Rejected' },
};

function MapViewportController({ items, focusedTarget, gpsCoords }) {
  const map = useMap();

  useEffect(() => {
    if (focusedTarget) {
      map.flyTo([focusedTarget.latitude, focusedTarget.longitude], 16, { duration: 0.7 });
      return;
    }
    if (items.length > 0) {
      const bounds = L.latLngBounds(items.map((item) => [item.latitude, item.longitude]));
      map.fitBounds(bounds, { padding: [48, 48], maxZoom: 15 });
      return;
    }
    if (gpsCoords) {
      map.flyTo([gpsCoords.latitude, gpsCoords.longitude], 15, { duration: 0.7 });
    }
  }, [map, items, focusedTarget, gpsCoords]);

  return null;
}

function formatDate(isoString) {
  if (!isoString) return '—';
  const d = new Date(isoString);
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString();
}

export default function DamageMapPage({ adminView = false }) {
  const { isAdmin } = useAuth();
  const effectiveAdminMode = adminView && isAdmin;

  const [statusFilter, setStatusFilter] = useState('');
  const [mapData, setMapData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [focusedItem, setFocusedItem] = useState(null);

  const geo = useGeolocation();
  const gpsIcon = useMemo(() => createUserGpsIcon(), []);

  const loadLocations = useCallback(async (filter = statusFilter) => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchMapLocations(filter);
      setMapData(data);
      setFocusedItem(null);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load geo-tagged report locations.'));
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    loadLocations(statusFilter);
  }, [statusFilter, loadLocations]);

  const items = mapData?.items || [];

  return (
    <DashboardLayout
      mode={effectiveAdminMode ? 'admin' : 'user'}
      title={effectiveAdminMode ? 'All Reported Damage Map' : 'My Damage Location Map'}
      subtitle={
        effectiveAdminMode
          ? 'OpenStreetMap view of all citizens’ real geo-tagged reports'
          : 'OpenStreetMap view of your real geo-tagged road reports'
      }
    >
      {/* Controls Row */}
      <div className="rc-card p-3 mb-4">
        <div className="row g-3 align-items-center">
          <div className="col-md-5">
            <label className="form-label small fw-semibold mb-1 d-flex align-items-center gap-1">
              <Filter size={14} />
              Filter Reports by Status
            </label>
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

          <div className="col-md-7 d-flex flex-wrap justify-content-md-end gap-2 align-items-end">
            <button
              type="button"
              onClick={geo.captureLocation}
              disabled={geo.status === 'locating'}
              className="btn btn-sm btn-rc-primary d-inline-flex align-items-center gap-1"
            >
              {geo.status === 'locating' ? (
                <>
                  <span className="spinner-border spinner-border-sm" />
                  Locating…
                </>
              ) : (
                <>
                  <Crosshair size={15} />
                  Capture My GPS
                </>
              )}
            </button>
            {geo.coords && (
              <button
                type="button"
                onClick={geo.clearLocation}
                className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
              >
                <XCircle size={15} />
                Clear GPS
              </button>
            )}
            <button
              type="button"
              onClick={() => loadLocations(statusFilter)}
              className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={15} />
              Refresh Map
            </button>
          </div>
        </div>
      </div>

      {/* Real Browser Geolocation Status */}
      {geo.error && <ErrorAlert message={geo.error} className="mb-3" />}
      {geo.coords && (
        <div className="alert alert-info d-flex flex-wrap align-items-center justify-content-between gap-2 small rounded-3 mb-3">
          <div className="d-flex align-items-center gap-2">
            <Navigation size={16} />
            <span>
              <strong>Real GPS Captured:</strong> {geo.coords.latitude.toFixed(6)},{' '}
              {geo.coords.longitude.toFixed(6)}
              {geo.coords.accuracy !== null ? ` (±${geo.coords.accuracy} m)` : ''}
            </span>
          </div>
          <span className="text-muted">Browser Geolocation API</span>
        </div>
      )}

      {/* API Error */}
      {error && <ErrorAlert message={error} className="mb-3" />}

      {/* Summary Counts */}
      {!loading && mapData && (
        <div className="d-flex flex-wrap gap-2 align-items-center mb-3">
          <StatusBadge variant="teal">
            <MapPin size={12} />
            {mapData.total_geo_tagged} Geo-Tagged Report{mapData.total_geo_tagged === 1 ? '' : 's'}
          </StatusBadge>
          {mapData.total_without_coordinates > 0 && (
            <StatusBadge variant="amber">
              {mapData.total_without_coordinates} report
              {mapData.total_without_coordinates === 1 ? '' : 's'} without GPS coordinates (excluded)
            </StatusBadge>
          )}
          <StatusBadge variant={mapData.scope === 'admin' ? 'navy' : 'green'}>
            Scope: {mapData.scope === 'admin' ? 'All Citizens (Admin)' : 'My Reports Only'}
          </StatusBadge>
        </div>
      )}

      <div className="row g-4">
        {/* Map Column */}
        <div className="col-lg-8">
          <div className="rc-card overflow-hidden">
            {loading ? (
              <div className="d-flex flex-column align-items-center justify-content-center p-5" style={{ height: 480 }}>
                <div className="spinner-border text-info mb-3" role="status" />
                <p className="text-muted small mb-0">Loading geo-tagged report locations…</p>
              </div>
            ) : (
              <div style={{ height: 480, width: '100%' }}>
                <MapContainer
                  center={[20, 0]}
                  zoom={2}
                  style={{ height: '100%', width: '100%' }}
                  scrollWheelZoom
                >
                  <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  />

                  <MapViewportController
                    items={items}
                    focusedTarget={focusedItem}
                    gpsCoords={geo.coords}
                  />

                  {/* Real Browser GPS Location Marker + Accuracy Circle */}
                  {geo.coords && (
                    <>
                      <Marker
                        position={[geo.coords.latitude, geo.coords.longitude]}
                        icon={gpsIcon}
                      >
                        <Popup>
                          <div className="small">
                            <strong>Your Real GPS Position</strong>
                            <br />
                            Lat: {geo.coords.latitude.toFixed(6)}
                            <br />
                            Lng: {geo.coords.longitude.toFixed(6)}
                            {geo.coords.accuracy !== null && (
                              <>
                                <br />
                                Accuracy: &plusmn;{geo.coords.accuracy} m
                              </>
                            )}
                          </div>
                        </Popup>
                      </Marker>
                      {geo.coords.accuracy !== null && (
                        <Circle
                          center={[geo.coords.latitude, geo.coords.longitude]}
                          radius={geo.coords.accuracy}
                          pathOptions={{ color: '#2563eb', fillColor: '#3b82f6', fillOpacity: 0.14 }}
                        />
                      )}
                    </>
                  )}

                  {/* Real Geo-Tagged Road Reports */}
                  {items.map((item) => {
                    const statusMeta = STATUS_BADGE[item.status] || {
                      variant: 'navy',
                      label: item.status,
                    };
                    return (
                      <Marker
                        key={item.id}
                        position={[item.latitude, item.longitude]}
                        icon={createStatusMarkerIcon(item.status)}
                      >
                        <Popup maxWidth={280}>
                          <div className="small">
                            <div className="d-flex justify-content-between align-items-center gap-2 mb-1">
                              <strong className="font-monospace">{item.report_code}</strong>
                              <StatusBadge variant={statusMeta.variant}>
                                {statusMeta.label}
                              </StatusBadge>
                            </div>
                            <div className="fw-semibold mb-2">{item.title}</div>
                            {item.image_url && (
                              <img
                                src={item.image_url}
                                alt={item.title}
                                className="img-fluid rounded border mb-2"
                                style={{ maxHeight: 120, width: '100%', objectFit: 'cover' }}
                              />
                            )}
                            <div>
                              <strong>Severity:</strong> {item.overall_severity}
                            </div>
                            <div>
                              <strong>Coords:</strong> {item.latitude.toFixed(6)},{' '}
                              {item.longitude.toFixed(6)}
                            </div>
                            {item.location_address && (
                              <div>
                                <strong>Address:</strong> {item.location_address}
                              </div>
                            )}
                            <div className="text-muted mt-1">{formatDate(item.created_at)}</div>
                          </div>
                        </Popup>
                      </Marker>
                    );
                  })}
                </MapContainer>
              </div>
            )}
          </div>
        </div>

        {/* Geo-Tagged Reports List Column */}
        <div className="col-lg-4">
          <div className="rc-card p-3 h-100" style={{ maxHeight: 480, overflowY: 'auto' }}>
            <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
              Geo-Tagged Reports
            </h6>

            {!loading && items.length === 0 ? (
              <div className="text-center p-4 bg-light rounded-4 border">
                <Info size={24} className="text-muted mb-2" />
                <div className="fw-semibold small mb-1">No Geo-Tagged Reports Found</div>
                <p className="small text-muted mb-0">
                  {statusFilter
                    ? 'No geo-tagged reports match the selected status filter.'
                    : 'No reports with verified GPS coordinates exist yet. Coordinates are never invented when unavailable.'}
                </p>
              </div>
            ) : (
              <div className="d-flex flex-column gap-2">
                {items.map((item) => {
                  const statusMeta = STATUS_BADGE[item.status] || {
                    variant: 'navy',
                    label: item.status,
                  };
                  const isActive = focusedItem?.id === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setFocusedItem(item)}
                      className={`text-start p-3 rounded-3 border bg-white ${
                        isActive ? 'border-info shadow-sm' : ''
                      }`}
                    >
                      <div className="d-flex justify-content-between align-items-center mb-1">
                        <span className="small font-monospace fw-semibold">{item.report_code}</span>
                        <StatusBadge variant={statusMeta.variant}>{statusMeta.label}</StatusBadge>
                      </div>
                      <div className="small fw-semibold mb-1">{item.title}</div>
                      <div className="text-muted" style={{ fontSize: '0.75rem' }}>
                        {item.latitude.toFixed(5)}, {item.longitude.toFixed(5)}
                        {item.location_address ? ` · ${item.location_address}` : ''}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Status Color Legend */}
      <div className="d-flex flex-wrap gap-3 small text-muted mt-3 align-items-center">
        <span className="fw-semibold text-dark">Marker Legend:</span>
        {[
          ['#0b1f3a', 'Submitted'],
          ['#d97706', 'Under Review'],
          ['#0d9488', 'Verified'],
          ['#0284c7', 'In Progress'],
          ['#10b981', 'Resolved'],
          ['#dc2626', 'Rejected'],
          ['#2563eb', 'Your Real GPS'],
        ].map(([color, label]) => (
          <span key={label} className="d-inline-flex align-items-center gap-1">
            <span
              style={{
                width: 10,
                height: 10,
                borderRadius: '50%',
                backgroundColor: color,
                display: 'inline-block',
              }}
            />
            {label}
          </span>
        ))}
      </div>
    </DashboardLayout>
  );
}
