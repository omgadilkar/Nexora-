import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { DashboardLayout } from './components/DashboardLayout';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { StudentsPage } from './pages/StudentsPage';
import { StaffPage } from './pages/StaffPage';
import { AcademicsPage } from './pages/AcademicsPage';
import { ComingSoonPage } from './pages/ComingSoonPage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="students" element={<StudentsPage />} />
            <Route path="staff" element={<StaffPage />} />
            <Route path="academics" element={<AcademicsPage />} />
            <Route
              path="attendance"
              element={
                <ComingSoonPage
                  title="Interactive Attendance Register"
                  description="The batch class attendance toggle matrix connects to /api/v1/attendance/mark and is scheduled for Week 7 (Day 31)."
                />
              }
            />
            <Route
              path="fees"
              element={
                <ComingSoonPage
                  title="Fee Management & Receipt Ledger"
                  description="Interactive fee invoicing, payment collection, and printable receipts connect to /api/v1/fees and are scheduled for Week 7 (Day 32)."
                />
              }
            />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
