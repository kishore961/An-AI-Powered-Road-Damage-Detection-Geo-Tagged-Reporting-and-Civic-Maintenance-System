import { Link } from 'react-router-dom';
import PublicNavbar from '../../components/layout/PublicNavbar';
import Footer from '../../components/layout/Footer';

export default function NotFoundPage() {
  return (
    <div className="d-flex flex-column min-vh-100">
      <PublicNavbar />
      <main className="flex-grow-1 d-flex align-items-center justify-content-center p-4">
        <div className="rc-card p-5 text-center" style={{ maxWidth: 460 }}>
          <h1 className="display-4 fw-bold mb-2" style={{ color: 'var(--rc-teal)' }}>
            404
          </h1>
          <h4 className="fw-bold mb-2" style={{ color: 'var(--rc-navy)' }}>
            Page Not Found
          </h4>
          <p className="text-muted small mb-4">
            The page you requested does not exist or will be added in a later RoadCare AI phase.
          </p>
          <Link to="/" className="btn btn-rc-primary">
            Back to Home
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
