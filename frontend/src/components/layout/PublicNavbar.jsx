import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { LayoutDashboard, LogOut, Menu, ShieldCheck, X } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export default function PublicNavbar() {
  const { isAuthenticated, isAdmin, user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    setOpen(false);
    navigate('/');
  };

  return (
    <nav className="navbar navbar-expand-lg sticky-top rc-navbar py-2">
      <div className="container">
        <Link className="navbar-brand d-flex align-items-center gap-2 fw-bold text-decoration-none" to="/">
          <span className="rc-brand-badge">
            <ShieldCheck size={22} />
          </span>
          <span style={{ color: 'var(--rc-navy)' }}>
            RoadCare <span style={{ color: 'var(--rc-teal)' }}>AI</span>
          </span>
        </Link>

        <button
          className="navbar-toggler border-0 shadow-none"
          type="button"
          aria-label="Toggle navigation"
          onClick={() => setOpen((prev) => !prev)}
        >
          {open ? <X size={22} /> : <Menu size={22} />}
        </button>

        <div className={`collapse navbar-collapse ${open ? 'show' : ''}`}>
          <ul className="navbar-nav me-auto ms-lg-4 gap-1 mt-3 mt-lg-0">
            <li className="nav-item">
              <NavLink className="nav-link" to="/" end onClick={() => setOpen(false)}>
                Home
              </NavLink>
            </li>
            <li className="nav-item">
              <NavLink className="nav-link" to="/about" onClick={() => setOpen(false)}>
                About
              </NavLink>
            </li>
            <li className="nav-item">
              <NavLink className="nav-link" to="/contact" onClick={() => setOpen(false)}>
                Contact
              </NavLink>
            </li>
          </ul>

          <div className="d-flex flex-column flex-lg-row align-items-lg-center gap-2 mt-3 mt-lg-0">
            {isAuthenticated ? (
              <>
                <span className="small text-muted d-none d-lg-inline me-1">
                  Signed in as <strong>{user?.full_name}</strong>
                </span>
                <Link
                  to={isAdmin ? '/admin/dashboard' : '/dashboard'}
                  className="btn btn-rc-primary d-inline-flex align-items-center justify-content-center gap-2"
                  onClick={() => setOpen(false)}
                >
                  <LayoutDashboard size={16} />
                  Dashboard
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="btn btn-outline-secondary d-inline-flex align-items-center justify-content-center gap-2 rounded-3"
                >
                  <LogOut size={16} />
                  Logout
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/admin/login"
                  className="btn btn-link text-decoration-none fw-semibold px-2"
                  style={{ color: 'var(--rc-navy)' }}
                  onClick={() => setOpen(false)}
                >
                  Admin Portal
                </Link>
                <Link
                  to="/login"
                  className="btn btn-rc-outline"
                  onClick={() => setOpen(false)}
                >
                  User Login
                </Link>
                <Link
                  to="/register"
                  className="btn btn-rc-primary"
                  onClick={() => setOpen(false)}
                >
                  Register
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
