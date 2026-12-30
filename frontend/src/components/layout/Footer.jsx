import { Link } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="rc-footer py-5 mt-auto">
      <div className="container">
        <div className="row g-4 align-items-start">
          <div className="col-md-5">
            <div className="d-flex align-items-center gap-2 mb-3">
              <span className="rc-brand-badge">
                <ShieldCheck size={20} />
              </span>
              <span className="fs-5 fw-bold text-white">RoadCare AI</span>
            </div>
            <p className="small text-light opacity-75 mb-0" style={{ maxWidth: 380 }}>
              AI-powered road damage detection, geo-tagged citizen reporting, and civic
              maintenance tracking built with React, FastAPI, PostgreSQL, OpenCV, and YOLOv8.
            </p>
          </div>
          <div className="col-6 col-md-3">
            <h6 className="text-white fw-semibold mb-3">Navigation</h6>
            <ul className="list-unstyled small d-flex flex-column gap-2 mb-0">
              <li><Link to="/">Home</Link></li>
              <li><Link to="/about">About</Link></li>
              <li><Link to="/contact">Contact</Link></li>
            </ul>
          </div>
          <div className="col-6 col-md-4">
            <h6 className="text-white fw-semibold mb-3">Portals</h6>
            <ul className="list-unstyled small d-flex flex-column gap-2 mb-0">
              <li><Link to="/register">Citizen Registration</Link></li>
              <li><Link to="/login">Citizen Login</Link></li>
              <li><Link to="/admin/login">Administrator Login</Link></li>
            </ul>
          </div>
        </div>
        <hr className="border-secondary opacity-25 my-4" />
        <div className="d-flex flex-column flex-sm-row justify-content-between align-items-center gap-2 small opacity-75">
          <span>&copy; {new Date().getFullYear()} RoadCare AI Civic Platform.</span>
          <span>Smart-City Road Monitoring System</span>
        </div>
      </div>
    </footer>
  );
}
