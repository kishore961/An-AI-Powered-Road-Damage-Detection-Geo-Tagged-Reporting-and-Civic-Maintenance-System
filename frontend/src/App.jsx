import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './routes/ProtectedRoute';

import HomePage from './pages/public/HomePage';
import AboutPage from './pages/public/AboutPage';
import ContactPage from './pages/public/ContactPage';
import RegisterPage from './pages/public/RegisterPage';
import UserLoginPage from './pages/public/UserLoginPage';
import AdminLoginPage from './pages/public/AdminLoginPage';
import NotFoundPage from './pages/public/NotFoundPage';

import UserDashboardPage from './pages/user/UserDashboardPage';
import ProfilePage from './pages/user/ProfilePage';
import ImageUploadPage from './pages/user/ImageUploadPage';
import CameraCapturePage from './pages/user/CameraCapturePage';
import DamageMapPage from './pages/common/DamageMapPage';
import DetectionResultsPage from './pages/user/DetectionResultsPage';
import SubmitComplaintPage from './pages/user/SubmitComplaintPage';
import MyReportsPage from './pages/user/MyReportsPage';
import ReportDetailsPage from './pages/common/ReportDetailsPage';
import AdminDashboardPage from './pages/admin/AdminDashboardPage';
import AdminAIMonitoringPage from './pages/admin/AdminAIMonitoringPage';
import AdminUsersPage from './pages/admin/AdminUsersPage';
import AdminComplaintsPage from './pages/admin/AdminComplaintsPage';
import AdminMaintenancePage from './pages/admin/AdminMaintenancePage';
import AdminAnalyticsPage from './pages/admin/AdminAnalyticsPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Pages */}
          <Route path="/" element={<HomePage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/login" element={<UserLoginPage />} />
          <Route path="/admin/login" element={<AdminLoginPage />} />

          {/* Protected User Routes */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <UserDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/upload"
            element={
              <ProtectedRoute>
                <ImageUploadPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/camera"
            element={
              <ProtectedRoute>
                <CameraCapturePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/map"
            element={
              <ProtectedRoute>
                <DamageMapPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/detection-results"
            element={
              <ProtectedRoute>
                <DetectionResultsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/submit-complaint"
            element={
              <ProtectedRoute>
                <SubmitComplaintPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/my-reports"
            element={
              <ProtectedRoute>
                <MyReportsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/reports/:id"
            element={
              <ProtectedRoute>
                <ReportDetailsPage />
              </ProtectedRoute>
            }
          />

          {/* Protected Administrator Routes */}
          <Route
            path="/admin/dashboard"
            element={
              <ProtectedRoute requireAdmin>
                <AdminDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/map"
            element={
              <ProtectedRoute requireAdmin>
                <DamageMapPage adminView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/ai-monitoring"
            element={
              <ProtectedRoute requireAdmin>
                <AdminAIMonitoringPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute requireAdmin>
                <AdminUsersPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/complaints"
            element={
              <ProtectedRoute requireAdmin>
                <AdminComplaintsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/maintenance"
            element={
              <ProtectedRoute requireAdmin>
                <AdminMaintenancePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/analytics"
            element={
              <ProtectedRoute requireAdmin>
                <AdminAnalyticsPage />
              </ProtectedRoute>
            }
          />

          {/* Fallback */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
