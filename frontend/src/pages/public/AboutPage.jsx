import { Cpu, Database, Layers, Shield } from 'lucide-react';
import PublicNavbar from '../../components/layout/PublicNavbar';
import Footer from '../../components/layout/Footer';

export default function AboutPage() {
  return (
    <div className="d-flex flex-column min-vh-100">
      <PublicNavbar />

      <section className="py-5" style={{ backgroundColor: 'var(--rc-navy)', color: '#fff' }}>
        <div className="container py-3">
          <span className="rc-hero-badge mb-3">About RoadCare AI</span>
          <h1 className="fw-bold mb-3">AI-Assisted Civic Road Monitoring</h1>
          <p className="lead opacity-75 mb-0" style={{ maxWidth: 700 }}>
            RoadCare AI helps citizens and municipalities collaborate on safer streets by combining
            computer vision, accurate geo-tagging, and transparent repair tracking.
          </p>
        </div>
      </section>

      <section className="py-5">
        <div className="container">
          <div className="row g-4">
            <div className="col-md-6">
              <div className="rc-card p-4 h-100">
                <div className="rc-icon-tile rc-icon-teal mb-3"><Cpu size={22} /></div>
                <h5 className="fw-bold mb-2">Responsible AI &amp; Severity Scoring</h5>
                <p className="text-muted small mb-0">
                  Detection confidence from YOLOv8 only measures how certain the model is about a
                  bounding box — <strong>never physical damage severity</strong>. RoadCare AI stores
                  confidence and physical severity separately using a documented assessment method,
                  and explicitly reports when trained model weights are not yet loaded.
                </p>
              </div>
            </div>
            <div className="col-md-6">
              <div className="rc-card p-4 h-100">
                <div className="rc-icon-tile rc-icon-navy mb-3"><Shield size={22} /></div>
                <h5 className="fw-bold mb-2">Security &amp; Privacy First</h5>
                <p className="text-muted small mb-0">
                  Passwords are hashed with Argon2id, sessions use signed JWT tokens, and admin
                  endpoints enforce role-based access control backed by PostgreSQL audit logging.
                  GPS coordinates are never invented if location permission is denied.
                </p>
              </div>
            </div>
            <div className="col-md-6">
              <div className="rc-card p-4 h-100">
                <div className="rc-icon-tile rc-icon-green mb-3"><Database size={22} /></div>
                <h5 className="fw-bold mb-2">Structured PostgreSQL Schema</h5>
                <p className="text-muted small mb-0">
                  Backed by five normalized tables: <code>users</code>, <code>road_reports</code>,{' '}
                  <code>damage_detections</code>, <code>maintenance_records</code>, and{' '}
                  <code>admin_logs</code> — with foreign keys, check constraints, and timestamps.
                </p>
              </div>
            </div>
            <div className="col-md-6">
              <div className="rc-card p-4 h-100">
                <div className="rc-icon-tile rc-icon-amber mb-3"><Layers size={22} /></div>
                <h5 className="fw-bold mb-2">Technology Stack</h5>
                <p className="text-muted small mb-0">
                  React 18 + Vite + Bootstrap 5 frontend · Python 3.12 + FastAPI + SQLAlchemy
                  backend · PostgreSQL 17 · OpenStreetMap + Leaflet · Cloudinary · OpenCV &amp;
                  YOLOv8.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}
