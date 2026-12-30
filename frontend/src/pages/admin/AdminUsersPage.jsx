import { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Search, Shield, UserCheck, UserX } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { fetchAdminUsers, updateAdminUser } from '../../api/admin';
import { extractApiError } from '../../api/client';
import DashboardLayout from '../../components/layout/DashboardLayout';
import ErrorAlert from '../../components/common/ErrorAlert';
import StatusBadge from '../../components/common/StatusBadge';

export default function AdminUsersPage() {
  const { user: currentAdmin } = useAuth();
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);
  const [message, setMessage] = useState('');

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchAdminUsers({ search, role: roleFilter });
      setUsers(data);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load user accounts.'));
    } finally {
      setLoading(false);
    }
  }, [search, roleFilter]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleToggleActive = async (target) => {
    setBusyId(target.id);
    setError('');
    setMessage('');
    try {
      await updateAdminUser(target.id, { is_active: !target.is_active });
      setMessage(`Updated ${target.email} active state.`);
      await loadUsers();
    } catch (err) {
      setError(extractApiError(err, 'Could not update user status.'));
    } finally {
      setBusyId(null);
    }
  };

  const handleToggleRole = async (target) => {
    const nextRole = target.role === 'admin' ? 'user' : 'admin';
    if (!window.confirm(`Change role of ${target.email} to "${nextRole}"?`)) return;
    setBusyId(target.id);
    setError('');
    setMessage('');
    try {
      await updateAdminUser(target.id, { role: nextRole });
      setMessage(`Updated ${target.email} role to ${nextRole}.`);
      await loadUsers();
    } catch (err) {
      setError(extractApiError(err, 'Could not update user role.'));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <DashboardLayout
      mode="admin"
      title="User Management"
      subtitle="Search accounts, toggle activation, and manage role assignments"
    >
      <div className="rc-card p-3 mb-4">
        <div className="row g-2 align-items-center">
          <div className="col-md-6">
            <div className="input-group input-group-sm">
              <span className="input-group-text bg-white"><Search size={14} /></span>
              <input
                type="text"
                className="form-control"
                placeholder="Search by name, email, or city…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
          <div className="col-md-3">
            <select
              className="form-select form-select-sm"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
            >
              <option value="">All Roles</option>
              <option value="user">Citizen (user)</option>
              <option value="admin">Administrator (admin)</option>
            </select>
          </div>
          <div className="col-md-3 d-flex justify-content-md-end">
            <button
              type="button"
              onClick={loadUsers}
              className="btn btn-sm btn-rc-outline d-inline-flex align-items-center gap-1"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </div>
      </div>

      <ErrorAlert message={error} className="mb-3" />
      {message && <div className="alert alert-success small rounded-3 mb-3">{message}</div>}

      <div className="rc-card p-0 overflow-hidden">
        {loading ? (
          <div className="p-5 text-center">
            <div className="spinner-border text-info" role="status" />
          </div>
        ) : users.length === 0 ? (
          <div className="p-5 text-center small text-muted">No matching users found.</div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th>User</th>
                  <th>City</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Reports</th>
                  <th>Joined</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => {
                  const isSelf = u.id === currentAdmin?.id;
                  return (
                    <tr key={u.id}>
                      <td>
                        <div className="fw-semibold">
                          {u.full_name}{' '}
                          {isSelf && <span className="text-muted">(You)</span>}
                        </div>
                        <div className="text-muted">{u.email}</div>
                      </td>
                      <td>{u.city || '—'}</td>
                      <td>
                        <StatusBadge variant={u.role === 'admin' ? 'navy' : 'teal'}>
                          {u.role}
                        </StatusBadge>
                      </td>
                      <td>
                        <StatusBadge variant={u.is_active ? 'green' : 'red'}>
                          {u.is_active ? 'Active' : 'Disabled'}
                        </StatusBadge>
                      </td>
                      <td>{u.report_count}</td>
                      <td className="text-muted">{new Date(u.created_at).toLocaleDateString()}</td>
                      <td className="text-end">
                        <div className="d-inline-flex gap-1">
                          <button
                            type="button"
                            disabled={isSelf || busyId === u.id}
                            onClick={() => handleToggleRole(u)}
                            className="btn btn-sm btn-outline-secondary"
                            title={isSelf ? 'Cannot change your own role' : 'Toggle role'}
                          >
                            <Shield size={13} />
                          </button>
                          <button
                            type="button"
                            disabled={isSelf || busyId === u.id}
                            onClick={() => handleToggleActive(u)}
                            className={`btn btn-sm ${
                              u.is_active ? 'btn-outline-danger' : 'btn-outline-success'
                            }`}
                            title={isSelf ? 'Cannot deactivate yourself' : u.is_active ? 'Deactivate' : 'Activate'}
                          >
                            {u.is_active ? <UserX size={13} /> : <UserCheck size={13} />}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
