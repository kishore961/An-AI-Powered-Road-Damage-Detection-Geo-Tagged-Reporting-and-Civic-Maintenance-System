import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Camera,
  ClipboardList,
  Cpu,
  FilePlus2,
  Home,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  ShieldCheck,
  Upload,
  User,
  Users,
  Wrench,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import StatusBadge from '../common/StatusBadge';

const USER_MENU = [
  { label: 'Dashboard', to: '/dashboard', icon: LayoutDashboard, enabled: true },
  { label: 'My Profile', to: '/profile', icon: User, enabled: true },
  { label: 'Upload Image', to: '/upload', icon: Upload, enabled: true },
  { label: 'Camera Capture', to: '/camera', icon: Camera, enabled: true },
  { label: 'AI Detection', to: '/detection-results', icon: Cpu, enabled: true },
  { label: 'Submit Complaint', to: '/submit-complaint', icon: FilePlus2, enabled: true },
  { label: 'My Reports', to: '/my-reports', icon: ClipboardList, enabled: true },
  { label: 'Damage Map', to: '/map', icon: MapPin, enabled: true },
];

const ADMIN_MENU = [
  { label: 'Admin Dashboard', to: '/admin/dashboard', icon: LayoutDashboard, enabled: true },
  { label: 'My Profile', to: '/profile', icon: User, enabled: true },
  { label: 'User Management', to: '/admin/users', icon: Users, enabled: true },
  { label: 'Complaints', to: '/admin/complaints', icon: ClipboardList, enabled: true },
  { label: 'AI Monitoring', to: '/admin/ai-monitoring', icon: Activity, enabled: true },
  { label: 'Maintenance', to: '/admin/maintenance', icon: Wrench, enabled: true },
  { label: 'Damage Map', to: '/admin/map', icon: MapPin, enabled: true },
  { label: 'Analytics & Reports', to: '/admin/analytics', icon: BarChart3, enabled: true },
];

function getInitials(name = 'RC') {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || '')
    .join('');
}

export default function DashboardLayout({ title, subtitle, mode = 'user', children }) {
  const { user, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const menu = mode === 'admin' ? ADMIN_MENU : USER_MENU;

  const handleLogout = async () => {
    await logout();
    navigate(mode === 'admin' ? '/admin/login' : '/login');
  };

  return (
    <div className="rc-dashboard-shell">
      {sidebarOpen && (
        <div className="rc-sidebar-backdrop d-lg-none" onClick={() => setSidebarOpen(false)} />
      )}

      {/* Sidebar */}
      <aside className={`rc-sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="p-3 d-flex align-items-center justify-content-between border-bottom border-secondary border-opacity-25">
          <Link to="/" className="d-flex align-items-center gap-2 text-decoration-none">
            <span className="rc-brand-badge">
              <ShieldCheck size={20} />
            </span>
            <span className="fw-bold text-white fs-6">
              RoadCare <span style={{ color: '#2dd4bf' }}>AI</span>
            </span>
          </Link>
          <button
            type="button"
            className="btn btn-sm text-light d-lg-none border-0"
            aria-label="Close sidebar"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <nav className="rc-sidebar-nav">
          <div className="rc-sidebar-label">
            {mode === 'admin' ? 'Administration' : 'Citizen Workspace'}
          </div>

          {menu.map((item) => {
            const Icon = item.icon;
            if (!item.enabled) {
              return (
                <div
                  key={item.label}
                  className="rc-sidebar-link disabled"
                  title={`Available in ${item.phase}`}
                >
                  <span className="d-flex align-items-center gap-2">
                    <Icon size={18} />
                    <span>{item.label}</span>
                  </span>
                  <span className="rc-phase-pill">{item.phase}</span>
                </div>
              );
            }
            return (
              <NavLink
                key={item.label}
                to={item.to}
                className="rc-sidebar-link"
                onClick={() => setSidebarOpen(false)}
              >
                <span className="d-flex align-items-center gap-2">
                  <Icon size={18} />
                  <span>{item.label}</span>
                </span>
              </NavLink>
            );
          })}

          <div className="rc-sidebar-label mt-3">General</div>
          <Link to="/" className="rc-sidebar-link" onClick={() => setSidebarOpen(false)}>
            <span className="d-flex align-items-center gap-2">
              <Home size={18} />
              <span>Public Home</span>
            </span>
          </Link>
        </nav>

        <div className="p-3 border-top border-secondary border-opacity-25">
          <button
            type="button"
            onClick={handleLogout}
            className="rc-sidebar-link text-danger-emphasis"
          >
            <span className="d-flex align-items-center gap-2">
              <LogOut size={18} />
              <span>Logout</span>
            </span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="rc-dashboard-main">
        <header className="rc-topbar">
          <div className="d-flex align-items-center gap-3 min-w-0">
            <button
              type="button"
              className="btn btn-light border d-lg-none"
              aria-label="Open menu"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={20} />
            </button>
            <div className="text-truncate">
              <h5 className="fw-bold mb-0 text-truncate" style={{ color: 'var(--rc-navy)' }}>
                {title}
              </h5>
              {subtitle && <div className="small text-muted text-truncate">{subtitle}</div>}
            </div>
          </div>

          <div className="d-flex align-items-center gap-3">
            <StatusBadge variant={mode === 'admin' ? 'navy' : 'green'}>
              {mode === 'admin' ? 'Admin' : 'Citizen'}
            </StatusBadge>
            <div className="d-none d-sm-flex align-items-center gap-2">
              <span className="rc-avatar">{getInitials(user?.full_name)}</span>
              <div className="lh-sm">
                <div className="small fw-semibold">{user?.full_name}</div>
                <div className="text-muted" style={{ fontSize: '0.75rem' }}>
                  {user?.email}
                </div>
              </div>
            </div>
          </div>
        </header>

        <main className="p-3 p-md-4 flex-grow-1">{children}</main>
      </div>
    </div>
  );
}
