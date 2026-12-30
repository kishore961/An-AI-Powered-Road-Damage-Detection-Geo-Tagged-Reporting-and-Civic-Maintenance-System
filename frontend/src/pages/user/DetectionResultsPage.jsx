import { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Image as ImageIcon,
  Info,
  RefreshCw,
  ScanSearch,
  Upload,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchAiStatus, runRoadDamageDetection } from '../../api/ai';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

const SEVERITY_BADGE = {
  low: 'green',
  medium: 'amber',
  high: 'red',
  critical: 'red',
  unknown: 'navy',
};

export default function DetectionResultsPage() {
  const { isAdmin } = useAuth();
  const inputRef = useRef(null);

  const [aiStatus, setAiStatus] = useState(null);
  const [statusError, setStatusError] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');

  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState('');
  const [result, setResult] = useState(null);

  const loadStatus = useCallback(async () => {
    setStatusError('');
    try {
      const data = await fetchAiStatus();
      setAiStatus(data);
    } catch (err) {
      setStatusError(extractApiError(err, 'Could not fetch AI model readiness status.'));
    }
  }, []);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileChange = (file) => {
    setRunError('');
    setResult(null);
    if (!file) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setRunning(true);
    setRunError('');
    try {
      const data = await runRoadDamageDetection(selectedFile);
      setResult(data);
    } catch (err) {
      setRunError(extractApiError(err, 'AI analysis failed.'));
    } finally {
      setRunning(false);
    }
  };

  const modelReady = aiStatus?.model_status === 'ready';

  return (
    <DashboardLayout
      mode={isAdmin ? 'admin' : 'user'}
      title="AI Road Damage Detection"
      subtitle="OpenCV preprocessing & YOLOv8 inference with honest model-status reporting"
    >
      {statusError && <ErrorAlert message={statusError} className="mb-3" />}

      {/* Honest Model Status Banner */}
      {aiStatus && (
        <div
          className={`alert ${
            modelReady ? 'alert-success' : 'alert-warning'
          } d-flex flex-wrap align-items-start justify-content-between gap-2 rounded-3 mb-4`}
        >
          <div className="d-flex align-items-start gap-2 small">
            {modelReady ? (
              <CheckCircle2 size={18} className="flex-shrink-0 mt-1" />
            ) : (
              <AlertTriangle size={18} className="flex-shrink-0 mt-1" />
            )}
            <div>
              <div className="fw-semibold">
                YOLOv8 Model Status: <code>{aiStatus.model_status}</code>
              </div>
              <div>{aiStatus.message}</div>
            </div>
          </div>
          <div className="d-flex gap-2 align-items-center">
            <StatusBadge variant={aiStatus.opencv_available ? 'green' : 'red'}>
              OpenCV {aiStatus.opencv_available ? aiStatus.opencv_version : 'Unavailable'}
            </StatusBadge>
            <button
              type="button"
              onClick={loadStatus}
              className="btn btn-sm btn-light border d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={13} />
              Refresh
            </button>
          </div>
        </div>
      )}

      <div className="row g-4">
        {/* Input Image Panel */}
        <div className="col-lg-5">
          <div className="rc-card p-4 mb-4">
            <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
              1. Select Road Image
            </h6>

            <ErrorAlert message={runError} className="mb-3" />

            <input
              ref={inputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="form-control mb-3"
              onChange={(e) => handleFileChange(e.target.files?.[0])}
            />

            {previewUrl ? (
              <div className="text-center bg-light p-2 rounded-3 border mb-3">
                <img
                  src={previewUrl}
                  alt="Selected road input"
                  className="img-fluid rounded-2"
                  style={{ maxHeight: 240, objectFit: 'contain' }}
                />
              </div>
            ) : (
              <div className="text-center p-4 bg-light rounded-3 border mb-3 small text-muted">
                <ImageIcon size={24} className="mb-2 opacity-75" />
                <div>Choose a JPEG, PNG, or WebP road image to run OpenCV preprocessing &amp; YOLOv8 check.</div>
              </div>
            )}

            <button
              type="button"
              onClick={handleAnalyze}
              disabled={!selectedFile || running}
              className="btn btn-rc-primary w-100 d-inline-flex align-items-center justify-content-center gap-2"
            >
              {running ? (
                <>
                  <span className="spinner-border spinner-border-sm" />
                  Running OpenCV &amp; Checking Model…
                </>
              ) : (
                <>
                  <ScanSearch size={18} />
                  Run AI Analysis
                </>
              )}
            </button>
          </div>

          {/* Documented Severity Method Card */}
          {aiStatus?.severity_methodology && (
            <div className="rc-card p-4">
              <div className="d-flex align-items-center gap-2 mb-2">
                <Cpu size={18} style={{ color: 'var(--rc-teal-dark)' }} />
                <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                  Severity Method (Separate from Confidence)
                </h6>
              </div>
              <p className="small text-muted mb-2">
                Method: <code>{aiStatus.severity_methodology.method_name}</code> · Uses{' '}
                <strong>confidence_score</strong>?{' '}
                <StatusBadge variant="green">
                  {aiStatus.severity_methodology.uses_confidence_score ? 'Yes' : 'No'}
                </StatusBadge>
              </p>
              <div className="p-2 rounded bg-light border small font-monospace mb-2">
                {aiStatus.severity_methodology.formula}
              </div>
              <p className="small text-muted mb-0">
                {aiStatus.severity_methodology.limitation}
              </p>
            </div>
          )}
        </div>

        {/* Results Panel */}
        <div className="col-lg-7">
          <div className="rc-card p-4 h-100">
            <h6 className="fw-bold mb-3" style={{ color: 'var(--rc-navy)' }}>
              2. Detection &amp; Preprocessing Results
            </h6>

            {!result ? (
              <div className="text-center py-5 px-3 bg-light rounded-4 border">
                <Info size={26} className="text-muted mb-2" />
                <p className="small text-muted mb-0 mx-auto" style={{ maxWidth: 420 }}>
                  Upload an image and click <strong>Run AI Analysis</strong>. When{' '}
                  <code>road_damage_yolov8.pt</code> is missing, RoadCare AI still executes real
                  OpenCV preprocessing metrics and explicitly reports <code>missing_weights</code>{' '}
                  instead of fabricating detections.
                </p>
              </div>
            ) : (
              <div className="d-flex flex-column gap-3">
                <div className="d-flex flex-wrap gap-2 align-items-center">
                  <StatusBadge
                    variant={
                      result.ai_status === 'completed'
                        ? 'green'
                        : result.ai_status === 'missing_weights'
                        ? 'amber'
                        : 'navy'
                    }
                  >
                    AI Status: {result.ai_status}
                  </StatusBadge>
                  <StatusBadge variant={SEVERITY_BADGE[result.overall_severity] || 'navy'}>
                    Overall Severity: {result.overall_severity}
                  </StatusBadge>
                  <StatusBadge variant="teal">
                    Detections: {result.detections.length}
                  </StatusBadge>
                </div>

                <div
                  className={`alert ${
                    result.ai_status === 'completed' ? 'alert-success' : 'alert-warning'
                  } small rounded-3 mb-0`}
                >
                  {result.ai_notes}
                </div>

                {result.storage_notice && (
                  <div className="alert alert-light border small rounded-3 mb-0">
                    <Upload size={14} className="me-1" />
                    {result.storage_notice}
                  </div>
                )}

                {/* Images */}
                <div className="row g-3">
                  <div className={result.annotated_image_url ? 'col-md-6' : 'col-12'}>
                    <div className="small text-muted mb-1">Original Stored Image</div>
                    <img
                      src={result.original_image_url}
                      alt="Original road"
                      className="img-fluid rounded-3 border w-100"
                      style={{ maxHeight: 260, objectFit: 'contain', background: '#f8fafc' }}
                    />
                  </div>
                  {result.annotated_image_url && (
                    <div className="col-md-6">
                      <div className="small text-muted mb-1">Annotated Output (OpenCV)</div>
                      <img
                        src={result.annotated_image_url}
                        alt="Annotated detections"
                        className="img-fluid rounded-3 border w-100"
                        style={{ maxHeight: 260, objectFit: 'contain', background: '#f8fafc' }}
                      />
                    </div>
                  )}
                </div>

                {/* Real OpenCV Preprocessing Metrics */}
                <div className="p-3 rounded-3 bg-light border">
                  <div className="small fw-semibold mb-2">Real OpenCV Preprocessing Metrics</div>
                  <div className="row g-2 small">
                    <div className="col-6 col-sm-3">
                      <div className="text-muted">Original</div>
                      <div className="fw-semibold">
                        {result.preprocessing?.original_width
                          ? `${result.preprocessing.original_width}×${result.preprocessing.original_height}`
                          : '—'}
                      </div>
                    </div>
                    <div className="col-6 col-sm-3">
                      <div className="text-muted">Processed</div>
                      <div className="fw-semibold">
                        {result.preprocessing?.processed_width
                          ? `${result.preprocessing.processed_width}×${result.preprocessing.processed_height}`
                          : '—'}
                      </div>
                    </div>
                    <div className="col-6 col-sm-3">
                      <div className="text-muted">Brightness</div>
                      <div className="fw-semibold">
                        {result.preprocessing?.mean_brightness ?? '—'}
                      </div>
                    </div>
                    <div className="col-6 col-sm-3">
                      <div className="text-muted">Sharpness (Lap.)</div>
                      <div className="fw-semibold">
                        {result.preprocessing?.sharpness_laplacian_var ?? '—'}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Detections Table */}
                {result.detections.length > 0 && (
                  <div className="table-responsive">
                    <table className="table table-sm table-hover align-middle small mb-0">
                      <thead className="table-light">
                        <tr>
                          <th>Damage Class</th>
                          <th>Confidence</th>
                          <th>Physical Severity</th>
                          <th>Severity Score</th>
                          <th>Area Ratio</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.detections.map((d, idx) => (
                          <tr key={`${d.damage_type}-${idx}`}>
                            <td className="fw-semibold">{d.damage_type}</td>
                            <td>{(d.confidence_score * 100).toFixed(1)}%</td>
                            <td>
                              <StatusBadge variant={SEVERITY_BADGE[d.severity] || 'navy'}>
                                {d.severity}
                              </StatusBadge>
                            </td>
                            <td>{d.severity_score ?? '—'} / 100</td>
                            <td>{(d.box_area_ratio * 100).toFixed(2)}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
