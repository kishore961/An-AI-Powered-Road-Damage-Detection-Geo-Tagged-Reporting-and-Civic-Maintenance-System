import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Camera,
  CheckCircle2,
  Cloud,
  HardDrive,
  Image as ImageIcon,
  Info,
  RotateCcw,
  Upload,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchUploadConfig, formatBytes, uploadRoadImage } from '../../api/uploads';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

export default function ImageUploadPage() {
  const { isAdmin } = useAuth();
  const fileInputRef = useRef(null);

  const [config, setConfig] = useState(null);
  const [configError, setConfigError] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [dragging, setDragging] = useState(false);

  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const loadConfig = useCallback(async () => {
    setConfigError('');
    try {
      const data = await fetchUploadConfig();
      setConfig(data);
    } catch (err) {
      setConfigError(extractApiError(err, 'Could not load upload settings from the server.'));
    }
  }, []);

  useEffect(() => {
    loadConfig();
  }, [loadConfig]);

  // Revoke object URL to avoid browser memory leaks
  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const selectFile = (file) => {
    setError('');
    setResult(null);
    setProgress(0);
    if (!file) return;

    const allowed = config?.allowed_image_types || ['image/jpeg', 'image/png', 'image/webp'];
    const maxMb = config?.max_upload_size_mb || 10;
    const maxBytes = maxMb * 1024 * 1024;

    if (!allowed.includes(file.type)) {
      setError(`Unsupported file type (${file.type || 'unknown'}). Allowed: ${allowed.join(', ')}.`);
      return;
    }
    if (file.size === 0) {
      setError('Selected file is empty.');
      return;
    }
    if (file.size > maxBytes) {
      setError(`File exceeds the maximum allowed size of ${maxMb} MB.`);
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    selectFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setError('');
    setProgress(0);
    try {
      const uploaded = await uploadRoadImage(selectedFile, 'upload', setProgress);
      setResult(uploaded);
    } catch (err) {
      setError(extractApiError(err, 'Image upload failed. Please try again.'));
    } finally {
      setUploading(false);
    }
  };

  const handleReset = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl('');
    setSelectedFile(null);
    setResult(null);
    setError('');
    setProgress(0);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  return (
    <DashboardLayout
      mode={isAdmin ? 'admin' : 'user'}
      title="Upload Road Image"
      subtitle="Validate and store road damage photos securely"
    >
      {/* Honest Storage Provider Status Banner */}
      {configError && <ErrorAlert message={configError} className="mb-3" />}
      {config && (
        <div
          className={`alert ${
            config.cloudinary_configured ? 'alert-success' : 'alert-warning'
          } d-flex align-items-start justify-content-between flex-wrap gap-2 rounded-3 mb-4`}
        >
          <div className="d-flex align-items-start gap-2 small">
            {config.cloudinary_configured ? (
              <Cloud size={18} className="flex-shrink-0 mt-1" />
            ) : (
              <HardDrive size={18} className="flex-shrink-0 mt-1" />
            )}
            <div>
              <div className="fw-semibold">
                Active Storage:{' '}
                {config.cloudinary_configured
                  ? 'Cloudinary Cloud Storage'
                  : 'Local Development Fallback (NOT Cloudinary)'}
              </div>
              <div>
                {config.storage_notice ||
                  'Images are validated on the server and uploaded directly to Cloudinary.'}
              </div>
            </div>
          </div>
          <StatusBadge variant={config.cloudinary_configured ? 'green' : 'amber'}>
            Max {config.max_upload_size_mb} MB · JPEG / PNG / WebP
          </StatusBadge>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="rc-card p-4">
            <div className="d-flex align-items-center justify-content-between mb-3">
              <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                Select Road Photo
              </h6>
              <Link to="/camera" className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1">
                <Camera size={15} />
                Use Camera Instead
              </Link>
            </div>

            <ErrorAlert message={error} className="mb-3" />

            {/* Dropzone */}
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className="text-center p-5 rounded-4 border mb-3"
              style={{
                cursor: 'pointer',
                borderStyle: 'dashed',
                borderWidth: 2,
                borderColor: dragging ? 'var(--rc-teal)' : '#cbd5e1',
                backgroundColor: dragging ? 'var(--rc-teal-soft)' : '#f8fafc',
                transition: 'all 0.15s ease',
              }}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="d-none"
                onChange={(e) => selectFile(e.target.files?.[0])}
              />
              <span className="rc-icon-tile rc-icon-teal mx-auto mb-3">
                <Upload size={22} />
              </span>
              <h6 className="fw-bold mb-1">Drag &amp; drop a road image here</h6>
              <p className="small text-muted mb-0">
                or click to browse · Allowed: JPEG, PNG, WebP (max {config?.max_upload_size_mb || 10}{' '}
                MB)
              </p>
            </div>

            {selectedFile && (
              <div className="d-flex flex-wrap align-items-center justify-content-between gap-3 p-3 rounded-3 bg-light border mb-3 small">
                <div className="d-flex align-items-center gap-2 text-truncate">
                  <ImageIcon size={18} className="text-info flex-shrink-0" />
                  <div className="text-truncate">
                    <div className="fw-semibold text-truncate">{selectedFile.name}</div>
                    <div className="text-muted">
                      {selectedFile.type} · {formatBytes(selectedFile.size)}
                    </div>
                  </div>
                </div>
                <div className="d-flex gap-2">
                  <button
                    type="button"
                    className="btn btn-sm btn-outline-secondary"
                    onClick={handleReset}
                    disabled={uploading}
                  >
                    <RotateCcw size={14} /> Clear
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm btn-rc-primary d-inline-flex align-items-center gap-1"
                    onClick={handleUpload}
                    disabled={uploading || Boolean(result)}
                  >
                    {uploading ? (
                      <>
                        <span className="spinner-border spinner-border-sm" />
                        Uploading {progress}%
                      </>
                    ) : (
                      <>
                        <Upload size={14} />
                        Upload Image
                      </>
                    )}
                  </button>
                </div>
              </div>
            )}

            {uploading && (
              <div className="progress mb-3" style={{ height: 8 }}>
                <div
                  className="progress-bar progress-bar-striped progress-bar-animated"
                  style={{
                    width: `${progress}%`,
                    backgroundColor: 'var(--rc-teal)',
                  }}
                />
              </div>
            )}

            {previewUrl && !result && (
              <div className="text-center">
                <div className="small text-muted mb-2">Local Preview (not uploaded yet)</div>
                <img
                  src={previewUrl}
                  alt="Selected road preview"
                  className="img-fluid rounded-3 border"
                  style={{ maxHeight: 340, objectFit: 'contain' }}
                />
              </div>
            )}
          </div>
        </div>

        {/* Uploaded Result Panel */}
        <div className="col-lg-5">
          <div className="rc-card p-4 h-100">
            <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
              Upload Result
            </h6>

            {!result ? (
              <div className="text-center py-5 px-3 bg-light rounded-4 border">
                <Info size={24} className="text-muted mb-2" />
                <p className="small text-muted mb-0">
                  Server validation confirms MIME type, size limit, and real JPEG/PNG/WebP magic
                  bytes before storing your image.
                </p>
              </div>
            ) : (
              <div className="d-flex flex-column gap-3">
                <div className="alert alert-success d-flex align-items-center gap-2 small rounded-3 mb-0">
                  <CheckCircle2 size={18} />
                  <span>Image validated and stored successfully!</span>
                </div>

                {result.storage_notice && (
                  <div className="alert alert-warning small rounded-3 mb-0">
                    {result.storage_notice}
                  </div>
                )}

                <div className="text-center bg-light p-2 rounded-3 border">
                  <img
                    src={result.image_url}
                    alt="Stored road upload"
                    className="img-fluid rounded-2"
                    style={{ maxHeight: 240, objectFit: 'contain' }}
                  />
                </div>

                <div className="small d-flex flex-column gap-2">
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">Storage Provider</span>
                    <StatusBadge
                      variant={result.storage_provider === 'cloudinary' ? 'green' : 'amber'}
                    >
                      {result.storage_provider}
                    </StatusBadge>
                  </div>
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">MIME Type</span>
                    <span className="fw-semibold">{result.mime_type}</span>
                  </div>
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">File Size</span>
                    <span className="fw-semibold">{formatBytes(result.file_size_bytes)}</span>
                  </div>
                  <div className="d-flex justify-content-between border-bottom pb-2">
                    <span className="text-muted">Source</span>
                    <span className="fw-semibold text-capitalize">{result.source}</span>
                  </div>
                  {result.image_public_id && (
                    <div className="d-flex justify-content-between border-bottom pb-2">
                      <span className="text-muted">Cloudinary ID</span>
                      <span className="fw-semibold text-break ms-2">{result.image_public_id}</span>
                    </div>
                  )}
                </div>

                <button type="button" className="btn btn-rc-outline w-100" onClick={handleReset}>
                  Upload Another Image
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
