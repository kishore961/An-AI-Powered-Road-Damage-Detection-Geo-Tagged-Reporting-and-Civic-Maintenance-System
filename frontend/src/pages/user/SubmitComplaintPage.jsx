import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, CameraOff, Crosshair, FilePlus2, MapPin, Send, Upload, XCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useGeolocation } from '../../hooks/useGeolocation';
import { submitRoadReport } from '../../api/reports';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

export default function SubmitComplaintPage() {
  const { isAdmin } = useAuth();
  const navigate = useNavigate();
  const geo = useGeolocation();

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  const [mode, setMode] = useState('upload'); // upload | camera
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState('');

  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [form, setForm] = useState({
    title: '',
    description: '',
    location_address: '',
    landmark: '',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) videoRef.current.srcObject = null;
    setCameraActive(false);
  };

  useEffect(() => {
    return () => {
      stopCamera();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const setSelectedImage = (newFile) => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(newFile || null);
    setPreviewUrl(newFile ? URL.createObjectURL(newFile) : '');
    setError('');
  };

  const startCamera = async () => {
    setCameraError('');
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera capture is not supported here. Please use File Upload instead.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraActive(true);
    } catch (err) {
      setCameraError(
        err.name === 'NotAllowedError'
          ? 'Camera permission denied. Switch to File Upload or allow camera access in your browser.'
          : 'Could not start camera preview.'
      );
    }
  };

  const captureFrame = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth) return;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const captured = new File([blob], `complaint_${Date.now()}.jpg`, { type: 'image/jpeg' });
        setSelectedImage(captured);
        stopCamera();
      },
      'image/jpeg',
      0.92
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!file) {
      setError('Please upload or capture a road damage photo first.');
      return;
    }
    if (form.title.trim().length < 3) {
      setError('Complaint title must be at least 3 characters.');
      return;
    }

    setSubmitting(true);
    try {
      const created = await submitRoadReport(
        {
          title: form.title.trim(),
          description: form.description.trim(),
          location_address: form.location_address.trim(),
          landmark: form.landmark.trim(),
          latitude: geo.coords?.latitude ?? null,
          longitude: geo.coords?.longitude ?? null,
          gps_accuracy_meters: geo.coords?.accuracy ?? null,
          location_source: geo.coords ? 'gps' : 'unavailable',
        },
        file
      );
      navigate(`/reports/${created.id}`, { replace: true });
    } catch (err) {
      setError(extractApiError(err, 'Failed to submit road damage complaint.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout
      mode={isAdmin ? 'admin' : 'user'}
      title="Submit Road Damage Complaint"
      subtitle="Attach a road photo, optional real GPS location, and complaint details"
    >
      <ErrorAlert message={error} className="mb-4" />

      <form onSubmit={handleSubmit} className="row g-4">
        {/* Left: Photo + GPS */}
        <div className="col-lg-6">
          <div className="rc-card p-4 mb-4">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                1. Road Damage Photo *
              </h6>
              <div className="btn-group btn-group-sm">
                <button
                  type="button"
                  className={`btn ${mode === 'upload' ? 'btn-rc-primary' : 'btn-outline-secondary'}`}
                  onClick={() => {
                    stopCamera();
                    setMode('upload');
                  }}
                >
                  <Upload size={14} className="me-1" />
                  Upload
                </button>
                <button
                  type="button"
                  className={`btn ${mode === 'camera' ? 'btn-rc-primary' : 'btn-outline-secondary'}`}
                  onClick={() => setMode('camera')}
                >
                  <Camera size={14} className="me-1" />
                  Camera
                </button>
              </div>
            </div>

            {mode === 'upload' ? (
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="form-control mb-3"
                onChange={(e) => setSelectedImage(e.target.files?.[0])}
              />
            ) : (
              <div className="mb-3">
                <ErrorAlert message={cameraError} className="mb-2" />
                <div className="bg-dark rounded-3 overflow-hidden mb-2 text-center">
                  <video
                    ref={videoRef}
                    playsInline
                    muted
                    className={cameraActive ? 'w-100 d-block' : 'd-none'}
                    style={{ maxHeight: 260, objectFit: 'cover' }}
                  />
                  <canvas ref={canvasRef} className="d-none" />
                </div>
                <div className="d-flex gap-2">
                  {!cameraActive ? (
                    <button type="button" onClick={startCamera} className="btn btn-sm btn-rc-outline">
                      <Camera size={14} className="me-1" /> Start Camera
                    </button>
                  ) : (
                    <>
                      <button type="button" onClick={captureFrame} className="btn btn-sm btn-rc-primary">
                        Capture Photo
                      </button>
                      <button type="button" onClick={stopCamera} className="btn btn-sm btn-outline-danger">
                        <CameraOff size={14} className="me-1" /> Stop
                      </button>
                    </>
                  )}
                </div>
              </div>
            )}

            {previewUrl && (
              <div className="text-center bg-light p-2 rounded-3 border">
                <img
                  src={previewUrl}
                  alt="Complaint preview"
                  className="img-fluid rounded-2"
                  style={{ maxHeight: 260, objectFit: 'contain' }}
                />
                <div className="small text-muted mt-1">{file?.name}</div>
              </div>
            )}
          </div>

          {/* Optional Real GPS Card */}
          <div className="rc-card p-4">
            <div className="d-flex justify-content-between align-items-center mb-2">
              <h6 className="fw-bold mb-0 d-flex align-items-center gap-2" style={{ color: 'var(--rc-navy)' }}>
                <MapPin size={18} />
                2. Real GPS Location (Optional)
              </h6>
              <StatusBadge variant={geo.coords ? 'green' : 'navy'}>
                {geo.coords ? 'GPS Captured' : 'Not Captured'}
              </StatusBadge>
            </div>
            <p className="small text-muted mb-3">
              Coordinates are captured only from your browser&apos;s Geolocation API with your
              permission. If skipped or denied, the report is saved without fake coordinates.
            </p>
            <ErrorAlert message={geo.error} className="mb-3" />
            {geo.coords && (
              <div className="alert alert-info small rounded-3 mb-3">
                <strong>Lat:</strong> {geo.coords.latitude.toFixed(6)} · <strong>Lng:</strong>{' '}
                {geo.coords.longitude.toFixed(6)}
                {geo.coords.accuracy !== null ? ` (±${geo.coords.accuracy} m)` : ''}
              </div>
            )}
            <div className="d-flex gap-2">
              <button
                type="button"
                onClick={geo.captureLocation}
                disabled={geo.status === 'locating'}
                className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
              >
                {geo.status === 'locating' ? (
                  <>
                    <span className="spinner-border spinner-border-sm" /> Locating…
                  </>
                ) : (
                  <>
                    <Crosshair size={14} /> Capture My GPS
                  </>
                )}
              </button>
              {geo.coords && (
                <button
                  type="button"
                  onClick={geo.clearLocation}
                  className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
                >
                  <XCircle size={14} /> Clear
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Right: Complaint Details */}
        <div className="col-lg-6">
          <div className="rc-card p-4 h-100 d-flex flex-column justify-content-between">
            <div>
              <h6 className="fw-bold mb-3 d-flex align-items-center gap-2" style={{ color: 'var(--rc-navy)' }}>
                <FilePlus2 size={18} />
                3. Complaint Details
              </h6>
              <div className="d-flex flex-column gap-3">
                <div>
                  <label className="form-label small fw-semibold">Title *</label>
                  <input
                    type="text"
                    required
                    minLength={3}
                    maxLength={150}
                    className="form-control"
                    placeholder="e.g., Deep pothole near Central Bus Stop"
                    value={form.title}
                    onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))}
                  />
                </div>
                <div>
                  <label className="form-label small fw-semibold">Description (optional)</label>
                  <textarea
                    rows={4}
                    maxLength={2000}
                    className="form-control"
                    placeholder="Describe hazard size, traffic impact, or lane position..."
                    value={form.description}
                    onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
                  />
                </div>
                <div>
                  <label className="form-label small fw-semibold">Street / Area Address (optional)</label>
                  <input
                    type="text"
                    maxLength={300}
                    className="form-control"
                    placeholder="e.g., Anna Salai, Teynampet"
                    value={form.location_address}
                    onChange={(e) => setForm((p) => ({ ...p, location_address: e.target.value }))}
                  />
                </div>
                <div>
                  <label className="form-label small fw-semibold">Nearby Landmark (optional)</label>
                  <input
                    type="text"
                    maxLength={150}
                    className="form-control"
                    placeholder="e.g., Opposite Metro Gate 2"
                    value={form.landmark}
                    onChange={(e) => setForm((p) => ({ ...p, landmark: e.target.value }))}
                  />
                </div>
              </div>
            </div>

            <div className="pt-4 mt-4 border-top">
              <p className="small text-muted mb-3">
                On submit, the backend validates the image, runs OpenCV preprocessing + YOLOv8 check
                (recording <code>missing_weights</code> transparently if trained weights are not
                loaded), and saves the report to PostgreSQL.
              </p>
              <button
                type="submit"
                disabled={submitting}
                className="btn btn-rc-primary w-100 d-inline-flex align-items-center justify-content-center gap-2 py-2"
              >
                {submitting ? (
                  <>
                    <span className="spinner-border spinner-border-sm" />
                    Submitting Complaint…
                  </>
                ) : (
                  <>
                    <Send size={18} />
                    Submit Road Complaint
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </form>
    </DashboardLayout>
  );
}
