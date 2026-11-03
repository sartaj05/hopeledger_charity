import { Navigate, Route, Routes } from "react-router-dom";
import CharityLayout from "../components/layout/CharityLayout";
import SuperAdminLayout from "../components/layout/SuperAdminLayout";
import UserLayout from "../components/layout/UserLayout";

import LoginPage from "../features/auth/LoginPage";
import RegisterPage from "../features/auth/RegisterPage";
import PublicLedgerPage from "../features/public/PublicLedgerPage";

import CreateCharityCampaignPage from "../features/charity/campaigns/CreateCharityCampaignPage";
import CharityCampaignsPage from "../features/charity/campaigns/CharityCampaignsPage";
import CharityDashboardPage from "../features/charity/dashboard/CharityDashboardPage";
import CharityDonationHistoryPage from "../features/charity/donations/CharityDonationHistoryPage";
import CharityProfilePage from "../features/charity/profile/CharityProfilePage";

import DonateHelpRequestsPage from "../features/normalUser/helpRequests/DonateHelpRequestsPage";
import DonateCharitiesPage from "../features/normalUser/charities/DonateCharitiesPage";
import UserCampaignsPage from "../features/normalUser/campaigns/UserCampaignsPage";
import UserDashboardPage from "../features/normalUser/dashboard/UserDashboardPage";
import MyDonationHistoryPage from "../features/normalUser/donations/MyDonationHistoryPage";
import CreateHelpRequestPage from "../features/normalUser/helpRequests/CreateHelpRequestPage";
import MyHelpRequestsPage from "../features/normalUser/helpRequests/MyHelpRequestsPage";
import UploadHelpRequestDocumentsPage from "../features/normalUser/helpRequests/UploadHelpRequestDocumentsPage";

import SuperAdminDashboardPage from "../features/dashboard/SuperAdminDashboardPage";
import UserManagementPage from "../features/superadmin/users/UserManagementPage";
import FraudAlertsPage from "../features/superadmin/fraud/FraudAlertsPage";
import AuditLogsPage from "../features/superadmin/audit/AuditLogsPage";
import CampaignApprovalsPage from "../features/superadmin/campaigns/CampaignApprovalsPage";
import PendingCharitiesPage from "../features/superadmin/charities/PendingCharitiesPage";
import DonationRecordsPage from "../features/superadmin/donations/DonationRecordsPage";
import PendingHelpRequestsPage from "../features/superadmin/helpRequests/PendingHelpRequestsPage";
import AnalyticsPage from "../features/superadmin/analytics/AnalyticsPage";

import LandingPage from "../features/public/LandingPage";
import NotificationsPage from "../features/notifications/NotificationsPage";
import UserSupportPage from "../features/support/UserSupportPage";
import AdminSupportPage from "../features/superadmin/support/AdminSupportPage";
import ProtectedRoute from "./ProtectedRoute";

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

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/ledger" element={<PublicLedgerPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />

      <Route element={<ProtectedRoute allowedRoles={["NORMAL_USER"]} />}>
        <Route path="/user" element={<UserLayout />}>
          <Route index element={<Navigate to="/user/dashboard" replace />} />
          <Route path="dashboard" element={<UserDashboardPage />} />
          <Route path="notifications" element={<NotificationsPage />} />

          <Route path="campaigns" element={<UserCampaignsPage />} />
          <Route path="charities/donate" element={<DonateCharitiesPage />} />
          <Route
            path="help-requests/donate"
            element={<DonateHelpRequestsPage />}
          />

          <Route path="help-requests" element={<MyHelpRequestsPage />} />
          <Route
            path="help-requests/create"
            element={<CreateHelpRequestPage />}
          />
          <Route
            path="help-requests/:requestId/documents"
            element={<UploadHelpRequestDocumentsPage />}
          />

          <Route path="donations" element={<MyDonationHistoryPage />} />
          <Route path="support" element={<UserSupportPage />} />
        </Route>
      </Route>

      <Route element={<ProtectedRoute allowedRoles={["CHARITY"]} />}>
        <Route path="/charity" element={<CharityLayout />}>
          <Route index element={<Navigate to="/charity/dashboard" replace />} />
          <Route path="dashboard" element={<CharityDashboardPage />} />
          <Route path="notifications" element={<NotificationsPage />} />

          <Route path="profile" element={<CharityProfilePage />} />
          <Route path="campaigns" element={<CharityCampaignsPage />} />
          <Route
            path="campaigns/create"
            element={<CreateCharityCampaignPage />}
          />
          <Route path="donations" element={<CharityDonationHistoryPage />} />
        </Route>
      </Route>

      <Route
        element={
          <ProtectedRoute
            allowedRoles={["SUPERADMIN", "VERIFICATION_OFFICER"]}
          />
        }
      >
        <Route path="/superadmin" element={<SuperAdminLayout />}>
          <Route
            index
            element={<Navigate to="/superadmin/dashboard" replace />}
          />
          <Route path="dashboard" element={<SuperAdminDashboardPage />} />
          <Route path="notifications" element={<NotificationsPage />} />

          <Route path="users" element={<UserManagementPage />} />
          <Route path="charities" element={<PendingCharitiesPage />} />
          <Route path="campaigns" element={<CampaignApprovalsPage />} />
          <Route path="help-requests" element={<PendingHelpRequestsPage />} />
          <Route path="donations" element={<DonationRecordsPage />} />
          <Route path="audit-logs" element={<AuditLogsPage />} />
          <Route path="support" element={<AdminSupportPage />} />
          <Route path="fraud" element={<FraudAlertsPage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
        </Route>
      </Route>

      <Route path="/notifications" element={<Navigate to="/user/notifications" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default AppRoutes;
