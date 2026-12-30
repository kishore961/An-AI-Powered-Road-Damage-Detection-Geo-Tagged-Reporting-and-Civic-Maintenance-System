import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Lock, ShieldAlert } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { extractApiError } from '../../api/client';
import PublicNavbar from '../../components/layout/PublicNavbar';
import ErrorAlert from '../../components/common/ErrorAlert';

export default function AdminLoginPage() {
  const { adminLogin } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await adminLogin({ email: email.trim(), password });
      navigate('/admin/dashboard', { replace: true });
    } catch (err) {
      setError(extractApiError(err, 'Administrator sign-in failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-vh-100 d-flex flex-column">
      <PublicNavbar />
      <div className="rc-auth-wrapper flex-grow-1">
        <div className="container">
          <div className="row justify-content-center">
            <div className="col-xl-9">
              <div className="rc-auth-card row g-0">
                <div className="col-md-5 rc-auth-side-admin p-4 p-lg-5 d-flex flex-column justify-content-between">
                  <div>
                    <span className="rc-brand-badge mb-3">
                      <ShieldAlert size={22} />
                    </span>
                    <span className="rc-hero-badge mb-3 d-inline-flex">Restricted Access</span>
                    <h3 className="fw-bold mb-3">Administrator Portal</h3>
                    <p className="small opacity-75 mb-0">
                      Authorised municipal staff only. Every administrator login is verified against
                      PostgreSQL role permissions and recorded in <code>admin_logs</code>.
                    </p>
                  </div>
                  <div className="small opacity-75 mt-4">
                    Citizen user?{' '}
                    <Link to="/login" className="text-info fw-semibold">
                      Use Citizen Login
                    </Link>
                  </div>
                </div>

                <div className="col-md-7 p-4 p-lg-5">
                  <h4 className="fw-bold mb-1" style={{ color: 'var(--rc-navy)' }}>
                    Admin Sign In
                  </h4>
                  <p className="small text-muted mb-4">
                    Authenticated via <code>/api/v1/auth/admin/login</code>.
                  </p>

                  <ErrorAlert message={error} className="mb-3" />

                  <form onSubmit={handleSubmit} className="d-flex flex-column gap-3">
                    <div>
                      <label className="form-label small fw-semibold">Admin Email</label>
                      <input
                        type="email"
                        required
                        className="form-control"
                        placeholder="admin@municipality.gov"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="form-label small fw-semibold">Password</label>
                      <input
                        type="password"
                        required
                        className="form-control"
                        placeholder="Enter administrator password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="btn btn-rc-navy d-inline-flex align-items-center justify-content-center gap-2 py-2 mt-2"
                    >
                      {submitting ? (
                        <>
                          <span className="spinner-border spinner-border-sm" />
                          Verifying…
                        </>
                      ) : (
                        <>
                          <Lock size={18} />
                          Sign In to Admin Portal
                        </>
                      )}
                    </button>
                  </form>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
