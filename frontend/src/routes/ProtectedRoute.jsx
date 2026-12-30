import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ children, requireAdmin = false }) {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center bg-light">
        <div className="text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Verifying your session…</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    const loginPath = requireAdmin ? '/admin/login' : '/login';
    return <Navigate to={loginPath} state={{ from: location }} replace />;
  }

  if (requireAdmin && !isAdmin) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center p-4">
        <div className="rc-card p-5 text-center" style={{ maxWidth: 460 }}>
          <span className="rc-badge rc-badge-red mb-3">Access Restricted</span>
          <h4 className="fw-bold mb-2">Administrator Privileges Required</h4>
          <p className="text-muted mb-4">
            Your current account has the <strong>citizen (user)</strong> role and cannot open the
            RoadCare AI admin portal.
          </p>
          <a href="/dashboard" className="btn btn-rc-primary">
            Return to User Dashboard
          </a>
        </div>
      </div>
    );
  }

  return children;
}
