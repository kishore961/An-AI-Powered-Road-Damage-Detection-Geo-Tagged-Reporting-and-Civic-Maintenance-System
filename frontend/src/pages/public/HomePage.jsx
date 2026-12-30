import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  Cpu,
  Database,
  MapPin,
  Server,
  ShieldCheck,
  Wrench,
} from 'lucide-react';
import { fetchApiHealth, fetchDbHealth } from '../../api/auth';
import PublicNavbar from '../../components/layout/PublicNavbar';
import Footer from '../../components/layout/Footer';

const MODULES = [
  {
    icon: ShieldCheck,
    color: 'rc-icon-navy',
    title: 'User Management & Security',
    desc: 'Argon2id password hashing, JWT authentication, and strict citizen vs. administrator role checks.',
  },
  {
    icon: Camera,
    color: 'rc-icon-teal',
    title: 'Geo-Tagged Road Capture',
    desc: 'Upload road images or capture from camera with Browser Geolocation API and Leaflet maps.',
  },
  {
    icon: Cpu,
    color: 'rc-icon-green',
    title: 'YOLOv8 + OpenCV Detection',
    desc: 'Automated pothole, crack, and defect detection with bounding boxes and documented severity scoring.',
  },
  {
    icon: Wrench,
    color: 'rc-icon-amber',
    title: 'Civic Maintenance Tracking',
    desc: 'End-to-end complaint verification, repair work orders, audit logging, and analytics dashboards.',
  },
];

export default function HomePage() {
  const [status, setStatus] = useState({ checking: true, apiOk: false, dbOk: false, tables: 0 });

  useEffect(() => {
    let active = true;
    async function checkLiveStatus() {
      try {
        const [apiRes, dbRes] = await Promise.all([fetchApiHealth(), fetchDbHealth()]);
        if (!active) return;
        setStatus({
          checking: false,
          apiOk: apiRes.status === 'ok',
          dbOk: dbRes.connected === true && dbRes.status === 'ok',
          tables: dbRes.required_tables_present?.length || 0,
        });
      } catch {
        if (!active) return;
        setStatus({ checking: false, apiOk: false, dbOk: false, tables: 0 });
      }
    }
    checkLiveStatus();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="d-flex flex-column min-vh-100">
      <PublicNavbar />

      {/* Hero Section */}
      <section className="rc-hero py-5 py-lg-6">
        <div className="container py-lg-4">
          <div className="row align-items-center g-5">
            <div className="col-lg-7">
              <div className="rc-hero-badge mb-4">
                <CheckCircle2 size={16} />
                <span>Smart-City AI Civic Infrastructure Platform</span>
              </div>
              <h1 className="display-5 fw-bold mb-3 lh-sm">
                Detect Road Damage Faster.{' '}
                <span style={{ color: '#2dd4bf' }}>Fix Streets Smarter.</span>
              </h1>
              <p className="lead opacity-75 mb-4" style={{ maxWidth: 580 }}>
                RoadCare AI empowers citizens to report potholes, cracks, and surface defects with
                GPS coordinates and AI-assisted detection while giving city administrators full
                maintenance tracking.
              </p>
              <div className="d-flex flex-wrap gap-3">
                <Link
                  to="/register"
                  className="btn btn-rc-primary btn-lg d-inline-flex align-items-center gap-2"
                >
                  Report Road Damage
                  <ArrowRight size={18} />
                </Link>
                <Link to="/about" className="btn btn-outline-light btn-lg rounded-3 px-4">
                  Explore Architecture
                </Link>
              </div>
            </div>

            <div className="col-lg-5">
              <div className="rc-hero-panel p-4">
                <h6 className="text-uppercase small fw-semibold mb-3" style={{ color: '#99f6e4' }}>
                  Live System Status
                </h6>
                <div className="d-flex flex-column gap-3">
                  <div className="d-flex align-items-center justify-content-between p-3 rounded-3 bg-white bg-opacity-10">
                    <span className="d-flex align-items-center gap-2">
                      <Server size={18} className="text-info" />
                      FastAPI Backend
                    </span>
                    <span className={`rc-badge ${status.checking ? 'rc-badge-navy' : status.apiOk ? 'rc-badge-green' : 'rc-badge-red'}`}>
                      {status.checking ? 'Checking…' : status.apiOk ? 'Online' : 'Offline'}
                    </span>
                  </div>
                  <div className="d-flex align-items-center justify-content-between p-3 rounded-3 bg-white bg-opacity-10">
                    <span className="d-flex align-items-center gap-2">
                      <Database size={18} className="text-success" />
                      PostgreSQL Database
                    </span>
                    <span className={`rc-badge ${status.checking ? 'rc-badge-navy' : status.dbOk ? 'rc-badge-green' : 'rc-badge-amber'}`}>
                      {status.checking
                        ? 'Checking…'
                        : status.dbOk
                        ? `${status.tables}/5 Tables Ready`
                        : 'Unavailable'}
                    </span>
                  </div>
                  <div className="d-flex align-items-center justify-content-between p-3 rounded-3 bg-white bg-opacity-10">
                    <span className="d-flex align-items-center gap-2">
                      <MapPin size={18} className="text-warning" />
                      YOLOv8 AI Pipeline
                    </span>
                    <span className="rc-badge rc-badge-teal">Phase 9</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Four Core Modules */}
      <section className="py-5">
        <div className="container py-3">
          <div className="text-center mb-5">
            <span className="rc-badge rc-badge-teal mb-2">System Modules</span>
            <h2 className="fw-bold" style={{ color: 'var(--rc-navy)' }}>
              Four Integrated Civic Intelligence Modules
            </h2>
            <p className="text-muted mx-auto" style={{ maxWidth: 620 }}>
              Built with clean separation between user identity, geo-tagged media, AI detection,
              and public-works maintenance workflows.
            </p>
          </div>
          <div className="row g-4">
            {MODULES.map((mod) => {
              const Icon = mod.icon;
              return (
                <div className="col-md-6 col-lg-3" key={mod.title}>
                  <div className="rc-card rc-card-hover p-4 h-100">
                    <div className={`rc-icon-tile ${mod.color} mb-3`}>
                      <Icon size={22} />
                    </div>
                    <h5 className="fw-bold mb-2" style={{ color: 'var(--rc-navy)' }}>
                      {mod.title}
                    </h5>
                    <p className="small text-muted mb-0">{mod.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="py-5 bg-white border-top border-bottom">
        <div className="container py-3">
          <div className="text-center mb-5">
            <h2 className="fw-bold" style={{ color: 'var(--rc-navy)' }}>
              How RoadCare AI Works
            </h2>
          </div>
          <div className="row g-4">
            {[
              { step: '01', icon: Camera, title: 'Capture & Geo-Tag', text: 'Upload or snap a road photo and attach your live GPS coordinates with explicit browser permission.' },
              { step: '02', icon: Cpu, title: 'AI Inspection', text: 'OpenCV preprocesses the photo and YOLOv8 highlights defects with bounding boxes, confidence, and separate severity rules.' },
              { step: '03', icon: ClipboardCheck, title: 'Track Repair Progress', text: 'Municipal admins verify reports, schedule repairs, and update statuses until roads are restored.' },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div className="col-md-4" key={item.step}>
                  <div className="p-4 h-100 rounded-4 border" style={{ backgroundColor: 'var(--rc-bg)' }}>
                    <div className="d-flex justify-content-between align-items-center mb-3">
                      <span className="fw-bold fs-4" style={{ color: 'var(--rc-teal)' }}>
                        {item.step}
                      </span>
                      <Icon size={24} style={{ color: 'var(--rc-navy)' }} />
                    </div>
                    <h5 className="fw-bold mb-2">{item.title}</h5>
                    <p className="small text-muted mb-0">{item.text}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}
