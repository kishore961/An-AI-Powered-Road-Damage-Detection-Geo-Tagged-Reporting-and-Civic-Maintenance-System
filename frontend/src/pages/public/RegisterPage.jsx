import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CheckCircle2, UserPlus } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { extractApiError } from '../../api/client';
import PublicNavbar from '../../components/layout/PublicNavbar';
import ErrorAlert from '../../components/common/ErrorAlert';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    city: '',
    password: '',
    confirmPassword: '',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim() || null,
        city: form.city.trim() || null,
        password: form.password,
      });
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(extractApiError(err, 'Registration failed. Please check your details.'));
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
            <div className="col-xl-10">
              <div className="rc-auth-card row g-0">
                <div className="col-lg-5 rc-auth-side p-4 p-lg-5 d-flex flex-column justify-content-between">
                  <div>
                    <span className="rc-hero-badge mb-3">Citizen Portal</span>
                    <h3 className="fw-bold mb-3">Create Your RoadCare AI Account</h3>
                    <p className="small opacity-75 mb-4">
                      Join your city&apos;s smart road monitoring network. Registered accounts are
                      always created with the standard citizen role.
                    </p>
                    <ul className="list-unstyled small d-flex flex-column gap-2 opacity-90">
                      <li className="d-flex gap-2 align-items-center">
                        <CheckCircle2 size={16} className="text-info" />
                        Argon2id encrypted password storage
                      </li>
                      <li className="d-flex gap-2 align-items-center">
                        <CheckCircle2 size={16} className="text-info" />
                        Secure JWT authenticated sessions
                      </li>
                      <li className="d-flex gap-2 align-items-center">
                        <CheckCircle2 size={16} className="text-info" />
                        Track submitted road repair complaints
                      </li>
                    </ul>
                  </div>
                  <div className="small opacity-75 mt-4">
                    Already registered?{' '}
                    <Link to="/login" className="text-info fw-semibold">
                      Sign in here
                    </Link>
                  </div>
                </div>

                <div className="col-lg-7 p-4 p-lg-5">
                  <h4 className="fw-bold mb-1" style={{ color: 'var(--rc-navy)' }}>
                    Citizen Registration
                  </h4>
                  <p className="small text-muted mb-4">Fill in your details to get started.</p>

                  <ErrorAlert message={error} className="mb-3" />

                  <form onSubmit={handleSubmit} className="row g-3">
                    <div className="col-12">
                      <label className="form-label small fw-semibold">Full Name *</label>
                      <input
                        name="full_name"
                        type="text"
                        required
                        minLength={2}
                        className="form-control"
                        placeholder="e.g., Priya Nair"
                        value={form.full_name}
                        onChange={handleChange}
                      />
                    </div>
                    <div className="col-12">
                      <label className="form-label small fw-semibold">Email Address *</label>
                      <input
                        name="email"
                        type="email"
                        required
                        className="form-control"
                        placeholder="you@example.com"
                        value={form.email}
                        onChange={handleChange}
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold">Phone (optional)</label>
                      <input
                        name="phone"
                        type="tel"
                        className="form-control"
                        placeholder="+91 98765 43210"
                        value={form.phone}
                        onChange={handleChange}
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold">City (optional)</label>
                      <input
                        name="city"
                        type="text"
                        className="form-control"
                        placeholder="e.g., Chennai"
                        value={form.city}
                        onChange={handleChange}
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold">Password *</label>
                      <input
                        name="password"
                        type="password"
                        required
                        minLength={8}
                        className="form-control"
                        placeholder="Min 8 chars, letter + number"
                        value={form.password}
                        onChange={handleChange}
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold">Confirm Password *</label>
                      <input
                        name="confirmPassword"
                        type="password"
                        required
                        minLength={8}
                        className="form-control"
                        placeholder="Re-enter password"
                        value={form.confirmPassword}
                        onChange={handleChange}
                      />
                    </div>
                    <div className="col-12 mt-4">
                      <button
                        type="submit"
                        disabled={submitting}
                        className="btn btn-rc-primary w-100 d-inline-flex align-items-center justify-content-center gap-2 py-2"
                      >
                        {submitting ? (
                          <>
                            <span className="spinner-border spinner-border-sm" />
                            Creating Account…
                          </>
                        ) : (
                          <>
                            <UserPlus size={18} />
                            Create Account
                          </>
                        )}
                      </button>
                    </div>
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
