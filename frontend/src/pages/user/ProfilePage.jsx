import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, KeyRound, Lock, RefreshCw, Save, ShieldCheck, User } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { changeMyPassword, fetchMyProfile, updateMyProfile } from '../../api/users';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

function formatDate(isoString) {
  if (!isoString) return 'Never';
  const date = new Date(isoString);
  return Number.isNaN(date.getTime()) ? 'Unknown' : date.toLocaleString();
}

export default function ProfilePage() {
  const { user, isAdmin, updateUserState } = useAuth();

  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ full_name: '', phone: '', address: '', city: '' });
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const [saveSuccess, setSaveSuccess] = useState('');

  const [pwForm, setPwForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });
  const [pwSaving, setPwSaving] = useState(false);
  const [pwError, setPwError] = useState('');
  const [pwSuccess, setPwSuccess] = useState('');

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setLoadError('');
    try {
      const data = await fetchMyProfile();
      setProfile(data);
      updateUserState(data);
      setForm({
        full_name: data.full_name || '',
        phone: data.phone || '',
        address: data.address || '',
        city: data.city || '',
      });
    } catch (err) {
      setLoadError(extractApiError(err, 'Failed to load your profile.'));
    } finally {
      setLoading(false);
    }
  }, [updateUserState]);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    setSaveError('');
    setSaveSuccess('');

    if (form.full_name.trim().length < 2) {
      setSaveError('Full name must be at least 2 characters.');
      return;
    }

    setSaving(true);
    try {
      const updated = await updateMyProfile({
        full_name: form.full_name.trim(),
        phone: form.phone.trim() || null,
        address: form.address.trim() || null,
        city: form.city.trim() || null,
      });
      setProfile(updated);
      updateUserState(updated);
      setForm({
        full_name: updated.full_name || '',
        phone: updated.phone || '',
        address: updated.address || '',
        city: updated.city || '',
      });
      setSaveSuccess('Profile updated successfully.');
    } catch (err) {
      setSaveError(extractApiError(err, 'Could not update your profile.'));
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setPwError('');
    setPwSuccess('');

    if (pwForm.new_password !== pwForm.confirm_password) {
      setPwError('New password and confirmation do not match.');
      return;
    }

    setPwSaving(true);
    try {
      const res = await changeMyPassword({
        current_password: pwForm.current_password,
        new_password: pwForm.new_password,
      });
      setPwSuccess(res.message || 'Password updated successfully.');
      setPwForm({ current_password: '', new_password: '', confirm_password: '' });
    } catch (err) {
      setPwError(extractApiError(err, 'Could not update your password.'));
    } finally {
      setPwSaving(false);
    }
  };

  const completionFields = ['full_name', 'email', 'phone', 'address', 'city'];
  const filledCount = profile
    ? completionFields.filter((key) => Boolean(profile[key] && String(profile[key]).trim())).length
    : 0;
  const completionPercent = Math.round((filledCount / completionFields.length) * 100);

  return (
    <DashboardLayout
      mode={isAdmin ? 'admin' : 'user'}
      title="My Profile"
      subtitle={`Manage your account details for ${user?.email || 'your account'}`}
    >
      {loading && (
        <div className="rc-card p-5 text-center">
          <div className="spinner-border text-info mb-3" role="status" />
          <p className="text-muted mb-0">Loading your profile from PostgreSQL…</p>
        </div>
      )}

      {!loading && loadError && (
        <div className="rc-card p-4">
          <ErrorAlert message={loadError} className="mb-3" />
          <button
            type="button"
            onClick={loadProfile}
            className="btn btn-rc-outline d-inline-flex align-items-center gap-2"
          >
            <RefreshCw size={16} />
            Retry
          </button>
        </div>
      )}

      {!loading && !loadError && profile && (
        <div className="row g-4">
          {/* Editable Profile Details */}
          <div className="col-lg-7">
            <div className="rc-card p-4 mb-4">
              <div className="d-flex align-items-center justify-content-between mb-3">
                <div className="d-flex align-items-center gap-2">
                  <span className="rc-icon-tile rc-icon-teal" style={{ width: 40, height: 40 }}>
                    <User size={20} />
                  </span>
                  <div>
                    <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                      Personal Information
                    </h6>
                    <div className="small text-muted">
                      Only allowed self-service fields can be edited.
                    </div>
                  </div>
                </div>
                <StatusBadge variant={completionPercent === 100 ? 'green' : 'teal'}>
                  {completionPercent}% Complete
                </StatusBadge>
              </div>

              <div className="progress mb-4" style={{ height: 8 }}>
                <div
                  className="progress-bar"
                  role="progressbar"
                  style={{
                    width: `${completionPercent}%`,
                    background: 'linear-gradient(90deg, var(--rc-teal), var(--rc-green))',
                  }}
                />
              </div>

              <ErrorAlert message={saveError} className="mb-3" />
              {saveSuccess && (
                <div className="alert alert-success d-flex align-items-center gap-2 small rounded-3">
                  <CheckCircle2 size={18} />
                  <span>{saveSuccess}</span>
                </div>
              )}

              <form onSubmit={handleProfileSubmit} className="row g-3">
                <div className="col-12">
                  <label className="form-label small fw-semibold">Full Name *</label>
                  <input
                    type="text"
                    required
                    minLength={2}
                    maxLength={120}
                    className="form-control"
                    value={form.full_name}
                    onChange={(e) => setForm((prev) => ({ ...prev, full_name: e.target.value }))}
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label small fw-semibold">Phone Number</label>
                  <input
                    type="tel"
                    maxLength={20}
                    className="form-control"
                    placeholder="Add phone number"
                    value={form.phone}
                    onChange={(e) => setForm((prev) => ({ ...prev, phone: e.target.value }))}
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label small fw-semibold">City</label>
                  <input
                    type="text"
                    maxLength={100}
                    className="form-control"
                    placeholder="Add city"
                    value={form.city}
                    onChange={(e) => setForm((prev) => ({ ...prev, city: e.target.value }))}
                  />
                </div>
                <div className="col-12">
                  <label className="form-label small fw-semibold">Address</label>
                  <input
                    type="text"
                    maxLength={255}
                    className="form-control"
                    placeholder="Add street address"
                    value={form.address}
                    onChange={(e) => setForm((prev) => ({ ...prev, address: e.target.value }))}
                  />
                </div>
                <div className="col-12 d-flex justify-content-end pt-2">
                  <button
                    type="submit"
                    disabled={saving}
                    className="btn btn-rc-primary d-inline-flex align-items-center gap-2"
                  >
                    {saving ? (
                      <>
                        <span className="spinner-border spinner-border-sm" />
                        Saving…
                      </>
                    ) : (
                      <>
                        <Save size={16} />
                        Save Changes
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>

            {/* Change Password */}
            <div className="rc-card p-4">
              <div className="d-flex align-items-center gap-2 mb-3">
                <span className="rc-icon-tile rc-icon-navy" style={{ width: 40, height: 40 }}>
                  <KeyRound size={20} />
                </span>
                <div>
                  <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                    Change Password
                  </h6>
                  <div className="small text-muted">
                    Secured with Argon2id hashing on the server.
                  </div>
                </div>
              </div>

              <ErrorAlert message={pwError} className="mb-3" />
              {pwSuccess && (
                <div className="alert alert-success d-flex align-items-center gap-2 small rounded-3">
                  <CheckCircle2 size={18} />
                  <span>{pwSuccess}</span>
                </div>
              )}

              <form onSubmit={handlePasswordSubmit} className="row g-3">
                <div className="col-12">
                  <label className="form-label small fw-semibold">Current Password *</label>
                  <input
                    type="password"
                    required
                    className="form-control"
                    value={pwForm.current_password}
                    onChange={(e) =>
                      setPwForm((prev) => ({ ...prev, current_password: e.target.value }))
                    }
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label small fw-semibold">New Password *</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    className="form-control"
                    placeholder="Min 8 chars, letter + number"
                    value={pwForm.new_password}
                    onChange={(e) =>
                      setPwForm((prev) => ({ ...prev, new_password: e.target.value }))
                    }
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label small fw-semibold">Confirm New Password *</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    className="form-control"
                    value={pwForm.confirm_password}
                    onChange={(e) =>
                      setPwForm((prev) => ({ ...prev, confirm_password: e.target.value }))
                    }
                  />
                </div>
                <div className="col-12 d-flex justify-content-end pt-2">
                  <button
                    type="submit"
                    disabled={pwSaving}
                    className="btn btn-rc-navy d-inline-flex align-items-center gap-2"
                  >
                    {pwSaving ? (
                      <>
                        <span className="spinner-border spinner-border-sm" />
                        Updating…
                      </>
                    ) : (
                      <>
                        <Lock size={16} />
                        Update Password
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>
          </div>

          {/* Read-only Security & Account Info */}
          <div className="col-lg-5">
            <div className="rc-card p-4">
              <div className="d-flex align-items-center gap-2 mb-3">
                <span className="rc-icon-tile rc-icon-green" style={{ width: 40, height: 40 }}>
                  <ShieldCheck size={20} />
                </span>
                <div>
                  <h6 className="fw-bold mb-0" style={{ color: 'var(--rc-navy)' }}>
                    Protected Account Details
                  </h6>
                  <div className="small text-muted">Managed by RoadCare AI security rules.</div>
                </div>
              </div>

              <div className="d-flex flex-column gap-3 small">
                <div className="p-3 rounded-3 bg-light border">
                  <div className="text-muted mb-1">Email Address (Read-only)</div>
                  <div className="fw-semibold text-break">{profile.email}</div>
                </div>
                <div className="p-3 rounded-3 bg-light border d-flex align-items-center justify-content-between">
                  <div>
                    <div className="text-muted mb-1">Assigned Role (Locked)</div>
                    <div className="fw-semibold text-capitalize">{profile.role}</div>
                  </div>
                  <StatusBadge variant={profile.role === 'admin' ? 'navy' : 'teal'}>
                    <Lock size={12} />
                    Protected
                  </StatusBadge>
                </div>
                <div className="p-3 rounded-3 bg-light border d-flex align-items-center justify-content-between">
                  <div>
                    <div className="text-muted mb-1">Account Status</div>
                    <div className="fw-semibold">{profile.is_active ? 'Active' : 'Inactive'}</div>
                  </div>
                  <StatusBadge variant={profile.is_active ? 'green' : 'red'}>
                    {profile.is_active ? 'Verified' : 'Disabled'}
                  </StatusBadge>
                </div>
                <div className="p-3 rounded-3 bg-light border">
                  <div className="text-muted mb-1">Member Since</div>
                  <div className="fw-semibold">{formatDate(profile.created_at)}</div>
                </div>
                <div className="p-3 rounded-3 bg-light border">
                  <div className="text-muted mb-1">Last Login</div>
                  <div className="fw-semibold">{formatDate(profile.last_login_at)}</div>
                </div>
              </div>

              <p className="small text-muted mt-3 mb-0">
                Role and account status are enforced strictly on the server. Any attempt to submit
                protected fields is rejected with HTTP 422.
              </p>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
