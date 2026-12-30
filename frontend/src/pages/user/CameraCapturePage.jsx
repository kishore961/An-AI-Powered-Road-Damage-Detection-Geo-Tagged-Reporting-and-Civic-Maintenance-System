import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Camera,
  CameraOff,
  CheckCircle2,
  Cloud,
  HardDrive,
  RefreshCw,
  RotateCcw,
  Upload,
  Video,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchUploadConfig, formatBytes, uploadRoadImage } from '../../api/uploads';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

function friendlyCameraError(err) {
  if (!err) return 'Unable to access your camera.';
  if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
    return 'Camera permission was denied. Allow camera access in your browser address bar, then retry — or use Image Upload instead.';
  }
  if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
    return 'No camera device was detected on this computer. Please use the Image Upload page instead.';
  }
  if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
    return 'Your camera is currently in use by another application. Close other camera apps and try again.';
  }
  return err.message || 'Unable to start camera preview.';
}

export default function CameraCapturePage() {
  const { isAdmin } = useAuth();
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  const [config, setConfig] = useState(null);
  const [facingMode, setFacingMode] = useState('environment');
  const [cameraState, setCameraState] = useState('idle'); // idle | requesting | active | error
  const [cameraError, setCameraError] = useState('');

  const [capturedFile, setCapturedFile] = useState(null);
  const [capturedUrl, setCapturedUrl] = useState('');

  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploadError, setUploadError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    fetchUploadConfig().then(setConfig).catch(() => {});
  }, []);

  const stopStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  // Always turn off camera hardware and revoke blob URLs on unmount
  useEffect(() => {
    return () => {
      stopStream();
      if (capturedUrl) URL.revokeObjectURL(capturedUrl);
    };
  }, [stopStream, capturedUrl]);

  const startCamera = useCallback(
    async (mode = facingMode) => {
      setCameraError('');
      setUploadError('');

      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setCameraState('error');
        setCameraError(
          'Your browser does not support camera capture here (HTTPS or localhost is required). Use Image Upload instead.'
        );
        return;
      }

      stopStream();
      setCameraState('requesting');
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: mode }, width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        });
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
        setCameraState('active');
      } catch (err) {
        setCameraState('error');
        setCameraError(friendlyCameraError(err));
      }
    },
    [facingMode, stopStream]
  );

  const handleStopCamera = () => {
    stopStream();
    setCameraState('idle');
  };

  const handleSwitchCamera = () => {
    const next = facingMode === 'environment' ? 'user' : 'environment';
    setFacingMode(next);
    if (cameraState === 'active') {
      startCamera(next);
    }
  };

  const handleCapture = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth || !video.videoHeight) {
      setCameraError('Camera frame is not ready yet. Please wait a second and try again.');
      return;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setUploadError('Failed to capture image from camera frame.');
          return;
        }
        if (capturedUrl) URL.revokeObjectURL(capturedUrl);
        const file = new File([blob], `road_capture_${Date.now()}.jpg`, {
          type: 'image/jpeg',
        });
        setCapturedFile(file);
        setCapturedUrl(URL.createObjectURL(blob));
        setResult(null);
        setUploadError('');
        stopStream();
        setCameraState('idle');
      },
      'image/jpeg',
      0.92
    );
  };

  const handleRetake = () => {
    if (capturedUrl) URL.revokeObjectURL(capturedUrl);
    setCapturedUrl('');
    setCapturedFile(null);
    setResult(null);
    setUploadError('');
    setProgress(0);
    startCamera(facingMode);
  };

  const handleUpload = async () => {
    if (!capturedFile) return;
    setUploading(true);
    setUploadError('');
    setProgress(0);
    try {
      const uploaded = await uploadRoadImage(capturedFile, 'camera', setProgress);
      setResult(uploaded);
    } catch (err) {
      setUploadError(extractApiError(err, 'Failed to upload captured photo.'));
    } finally {
      setUploading(false);
    }
  };

  return (
    <DashboardLayout
      mode={isAdmin ? 'admin' : 'user'}
      title="Camera Capture"
      subtitle="Capture road damage directly from your device camera"
    >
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
            <span>
              <strong>
                {config.cloudinary_configured
                  ? 'Cloudinary Configured:'
                  : 'Local Development Fallback (NOT Cloudinary):'}
              </strong>{' '}
              {config.storage_notice || 'Captured photos will be uploaded to Cloudinary.'}
            </span>
          </div>
          <Link to="/upload" className="btn btn-sm btn-light border">
            Switch to File Upload
          </Link>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="rc-card p-4">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                Live Camera Viewfinder
              </h6>
              <StatusBadge variant={cameraState === 'active' ? 'green' : 'navy'}>
                {cameraState === 'active'
                  ? 'Camera Active'
                  : cameraState === 'requesting'
                  ? 'Requesting Permission…'
                  : 'Camera Off'}
              </StatusBadge>
            </div>

            <ErrorAlert message={cameraError} className="mb-3" />
            <ErrorAlert message={uploadError} className="mb-3" />

            {/* Video / Captured Image Area */}
            <div
              className="rounded-4 overflow-hidden bg-dark position-relative d-flex align-items-center justify-content-center mb-3"
              style={{ minHeight: 300 }}
            >
              <video
                ref={videoRef}
                playsInline
                muted
                className={cameraState === 'active' ? 'w-100 d-block' : 'd-none'}
                style={{ maxHeight: 420, objectFit: 'cover' }}
              />
              <canvas ref={canvasRef} className="d-none" />

              {capturedUrl && cameraState !== 'active' && (
                <img
                  src={capturedUrl}
                  alt="Captured road photo"
                  className="img-fluid w-100"
                  style={{ maxHeight: 420, objectFit: 'contain' }}
                />
              )}

              {cameraState !== 'active' && !capturedUrl && (
                <div className="text-center text-light p-5">
                  <Camera size={40} className="opacity-50 mb-3" />
                  <p className="small opacity-75 mb-0">
                    Click <strong>Start Camera</strong> to grant browser permission and preview your
                    camera.
                  </p>
                </div>
              )}
            </div>

            {/* Controls */}
            <div className="d-flex flex-wrap gap-2">
              {cameraState !== 'active' && !capturedUrl && (
                <button
                  type="button"
                  onClick={() => startCamera(facingMode)}
                  disabled={cameraState === 'requesting'}
                  className="btn btn-rc-primary d-inline-flex align-items-center gap-2"
                >
                  {cameraState === 'requesting' ? (
                    <>
                      <span className="spinner-border spinner-border-sm" />
                      Waiting for Permission…
                    </>
                  ) : (
                    <>
                      <Video size={18} />
                      Start Camera
                    </>
                  )}
                </button>
              )}

              {cameraState === 'active' && (
                <>
                  <button
                    type="button"
                    onClick={handleCapture}
                    className="btn btn-rc-primary d-inline-flex align-items-center gap-2"
                  >
                    <Camera size={18} />
                    Capture Photo
                  </button>
                  <button
                    type="button"
                    onClick={handleSwitchCamera}
                    className="btn btn-rc-outline d-inline-flex align-items-center gap-2"
                  >
                    <RefreshCw size={16} />
                    Switch ({facingMode === 'environment' ? 'Rear' : 'Front'})
                  </button>
                  <button
                    type="button"
                    onClick={handleStopCamera}
                    className="btn btn-outline-danger d-inline-flex align-items-center gap-2"
                  >
                    <CameraOff size={16} />
                    Stop Camera
                  </button>
                </>
              )}

              {capturedUrl && cameraState !== 'active' && (
                <>
                  <button
                    type="button"
                    onClick={handleUpload}
                    disabled={uploading || Boolean(result)}
                    className="btn btn-rc-primary d-inline-flex align-items-center gap-2"
                  >
                    {uploading ? (
                      <>
                        <span className="spinner-border spinner-border-sm" />
                        Uploading {progress}%
                      </>
                    ) : (
                      <>
                        <Upload size={18} />
                        Upload Captured Photo
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={handleRetake}
                    disabled={uploading}
                    className="btn btn-rc-outline d-inline-flex align-items-center gap-2"
                  >
                    <RotateCcw size={16} />
                    Retake
                  </button>
                </>
              )}
            </div>

            {uploading && (
              <div className="progress mt-3" style={{ height: 8 }}>
                <div
                  className="progress-bar progress-bar-striped progress-bar-animated"
                  style={{ width: `${progress}%`, backgroundColor: 'var(--rc-teal)' }}
                />
              </div>
            )}
          </div>
        </div>

        {/* Upload Result */}
        <div className="col-lg-5">
          <div className="rc-card p-4 h-100">
            <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
              Capture Upload Status
            </h6>

            {!result ? (
              <div className="p-4 bg-light rounded-4 border small text-muted">
                <p className="mb-2 fw-semibold text-dark">Tips for clear road photos:</p>
                <ul className="mb-0 ps-3 d-flex flex-column gap-1">
                  <li>Capture from a safe sidewalk position, never in active traffic.</li>
                  <li>Hold steady in daylight so cracks and pothole edges are sharp.</li>
                  <li>Captured images are verified on the server before storage.</li>
                </ul>
              </div>
            ) : (
              <div className="d-flex flex-column gap-3">
                <div className="alert alert-success d-flex align-items-center gap-2 small rounded-3 mb-0">
                  <CheckCircle2 size={18} />
                  <span>Captured photo validated and stored!</span>
                </div>
                {result.storage_notice && (
                  <div className="alert alert-warning small rounded-3 mb-0">
                    {result.storage_notice}
                  </div>
                )}
                <img
                  src={result.image_url}
                  alt="Uploaded camera capture"
                  className="img-fluid rounded-3 border"
                  style={{ maxHeight: 240, objectFit: 'contain' }}
                />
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
                    <span className="text-muted">File Size</span>
                    <span className="fw-semibold">{formatBytes(result.file_size_bytes)}</span>
                  </div>
                  <div className="d-flex justify-content-between">
                    <span className="text-muted">Source</span>
                    <span className="fw-semibold text-capitalize">{result.source}</span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
