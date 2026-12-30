import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogIn, ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { extractApiError } from '../../api/client';
import PublicNavbar from '../../components/layout/PublicNavbar';
import ErrorAlert from '../../components/common/ErrorAlert';

export default function UserLoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login({ email: email.trim(), password });
      if (user.role === 'admin') {
        navigate('/admin/dashboard', { replace: true });
      } else {
        navigate(redirectTo, { replace: true });
      }
    } catch (err) {
      setError(extractApiError(err, 'Invalid email or password.'));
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
                <div className="col-md-5 rc-auth-side p-4 p-lg-5 d-flex flex-column justify-content-between">
                  <div>
                    <span className="rc-brand-badge mb-3">
                      <ShieldCheck size={22} />
                    </span>
                    <h3 className="fw-bold mb-3">Welcome Back</h3>
                    <p className="small opacity-75 mb-0">
                      Sign in to your RoadCare AI account to view your dashboard, track reported
                      road defects, and monitor civic maintenance updates.
                    </p>
                  </div>
                  <div className="small opacity-75 mt-4">
                    Administrator?{' '}
                    <Link to="/admin/login" className="text-info fw-semibold">
                      Go to Admin Portal
                    </Link>
                  </div>
                </div>

                <div className="col-md-7 p-4 p-lg-5">
                  <h4 className="fw-bold mb-1" style={{ color: 'var(--rc-navy)' }}>
                    User Login
                  </h4>
                  <p className="small text-muted mb-4">
                    Sign in with your registered email and password.
                  </p>

                  <ErrorAlert message={error} className="mb-3" />

                  <form onSubmit={handleSubmit} className="d-flex flex-column gap-3">
                    <div>
                      <label className="form-label small fw-semibold">Email Address</label>
                      <input
                        type="email"
                        required
                        className="form-control"
                        placeholder="you@example.com"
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
                        placeholder="Enter your password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="btn btn-rc-primary d-inline-flex align-items-center justify-content-center gap-2 py-2 mt-2"
                    >
                      {submitting ? (
                        <>
                          <span className="spinner-border spinner-border-sm" />
                          Signing In…
                        </>
                      ) : (
                        <>
                          <LogIn size={18} />
                          Sign In
                        </>
                      )}
                    </button>
                  </form>

                  <div className="text-center small text-muted mt-4">
                    New to RoadCare AI?{' '}
                    <Link to="/register" className="fw-semibold" style={{ color: 'var(--rc-teal-dark)' }}>
                      Create an account
                    </Link>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
