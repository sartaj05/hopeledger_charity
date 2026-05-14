import { Navigate, Route, Routes } from "react-router-dom";
import SuperAdminLayout from "../components/layout/SuperAdminLayout";
import LoginPage from "../features/auth/LoginPage";
import RegisterPage from "../features/auth/RegisterPage";
import SuperAdminDashboardPage from "../features/dashboard/SuperAdminDashboardPage";
import ProtectedRoute from "./ProtectedRoute";

function HomePage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4">
      <div className="max-w-2xl rounded-2xl bg-white p-8 text-center shadow-xl">
        <h1 className="text-3xl font-bold text-slate-900">
          Charity & Donation Transparency Platform
        </h1>
        <p className="mt-3 text-slate-500">
          Public homepage will come in next frontend steps.
        </p>
      </div>
    </div>
  );
}

function UnauthorizedPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4">
      <div className="max-w-md rounded-2xl bg-white p-8 text-center shadow-xl">
        <h1 className="text-2xl font-bold text-red-600">Unauthorized</h1>
        <p className="mt-2 text-sm text-slate-500">
          You do not have permission to access this page.
        </p>
      </div>
    </div>
  );
}

function PlaceholderPage({ title }) {
  return (
    <div className="rounded-2xl bg-white p-8 shadow-sm ring-1 ring-slate-200">
      <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
      <p className="mt-2 text-sm text-slate-500">
        This page will be developed in upcoming steps.
      </p>
    </div>
  );
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />

      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />

      <Route element={<ProtectedRoute allowedRoles={["SUPERADMIN"]} />}>
        <Route path="/superadmin" element={<SuperAdminLayout />}>
          <Route index element={<Navigate to="/superadmin/dashboard" replace />} />
          <Route path="dashboard" element={<SuperAdminDashboardPage />} />
          <Route
            path="users"
            element={<PlaceholderPage title="User Management" />}
          />
          <Route
            path="charities"
            element={<PlaceholderPage title="Charity Approvals" />}
          />
          <Route
            path="help-requests"
            element={<PlaceholderPage title="Help Request Verification" />}
          />
          <Route
            path="donations"
            element={<PlaceholderPage title="Donation Records" />}
          />
          <Route
            path="fraud"
            element={<PlaceholderPage title="Fraud Alerts" />}
          />
          <Route
            path="analytics"
            element={<PlaceholderPage title="Analytics" />}
          />
        </Route>
      </Route>

      <Route
        path="/charity/dashboard"
        element={
          <div className="flex min-h-screen items-center justify-center bg-slate-100">
            <div className="rounded-2xl bg-white p-8 shadow-xl">
              Charity dashboard will come later.
            </div>
          </div>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default AppRoutes;