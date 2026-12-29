import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import CharityLayout from "../components/layout/CharityLayout";
import SuperAdminLayout from "../components/layout/SuperAdminLayout";
import UserLayout from "../components/layout/UserLayout";

const LoginPage = lazy(() => import("../features/auth/LoginPage"));
const RegisterPage = lazy(() => import("../features/auth/RegisterPage"));
const RequestPasswordResetPage = lazy(() => import("../features/auth/RequestPasswordResetPage"));
const ResetPasswordPage = lazy(() => import("../features/auth/ResetPasswordPage"));
const PublicLedgerPage = lazy(() => import("../features/public/PublicLedgerPage"));
const PublicCampaignDetailPage = lazy(() => import("../features/public/PublicCampaignDetailPage"));
const LegalPage = lazy(() => import("../features/public/LegalPage"));

const CreateCharityCampaignPage = lazy(() => import("../features/charity/campaigns/CreateCharityCampaignPage"));
const CharityCampaignsPage = lazy(() => import("../features/charity/campaigns/CharityCampaignsPage"));
const CharityDashboardPage = lazy(() => import("../features/charity/dashboard/CharityDashboardPage"));
const CharityDonationHistoryPage = lazy(() => import("../features/charity/donations/CharityDonationHistoryPage"));
const CharityPayoutLedgerPage = lazy(() => import("../features/charity/payouts/CharityPayoutLedgerPage"));
const CharityRefundRequestsPage = lazy(() => import("../features/charity/refunds/CharityRefundRequestsPage"));
const CharityTaxCompliancePage = lazy(() => import("../features/charity/tax/CharityTaxCompliancePage"));
const CharityKYCAlertsPage = lazy(() => import("../features/charity/kyc/CharityKYCAlertsPage"));
const CharityProfilePage = lazy(() => import("../features/charity/profile/CharityProfilePage"));
const CharityDocumentsPage = lazy(() => import("../features/charity/documents/CharityDocumentsPage"));

const DonateHelpRequestsPage = lazy(() => import("../features/normalUser/helpRequests/DonateHelpRequestsPage"));
const DonateCharitiesPage = lazy(() => import("../features/normalUser/charities/DonateCharitiesPage"));
const UserCampaignsPage = lazy(() => import("../features/normalUser/campaigns/UserCampaignsPage"));
const UserDashboardPage = lazy(() => import("../features/normalUser/dashboard/UserDashboardPage"));
const ProfilePage = lazy(() => import("../features/profile/ProfilePage"));
const PrivacyRightsPage = lazy(() => import("../features/profile/PrivacyRightsPage"));
const MyDonationHistoryPage = lazy(() => import("../features/normalUser/donations/MyDonationHistoryPage"));
const CreateHelpRequestPage = lazy(() => import("../features/normalUser/helpRequests/CreateHelpRequestPage"));
const MyHelpRequestsPage = lazy(() => import("../features/normalUser/helpRequests/MyHelpRequestsPage"));
const UploadHelpRequestDocumentsPage = lazy(() => import("../features/normalUser/helpRequests/UploadHelpRequestDocumentsPage"));

const RoleDashboardPage = lazy(() => import("../features/dashboard/RoleDashboardPage"));
const UserManagementPage = lazy(() => import("../features/superadmin/users/UserManagementPage"));
const FraudAlertsPage = lazy(() => import("../features/superadmin/fraud/FraudAlertsPage"));
const AuditLogsPage = lazy(() => import("../features/superadmin/audit/AuditLogsPage"));
const CampaignApprovalsPage = lazy(() => import("../features/superadmin/campaigns/CampaignApprovalsPage"));
const PendingCharitiesPage = lazy(() => import("../features/superadmin/charities/PendingCharitiesPage"));
const DonationRecordsPage = lazy(() => import("../features/superadmin/donations/DonationRecordsPage"));
const PendingHelpRequestsPage = lazy(() => import("../features/superadmin/helpRequests/PendingHelpRequestsPage"));
const AnalyticsPage = lazy(() => import("../features/superadmin/analytics/AnalyticsPage"));
const AdvancedReportsPage = lazy(() => import("../features/superadmin/reports/AdvancedReportsPage"));
const ProductionReadinessPage = lazy(() => import("../features/superadmin/launch/ProductionReadinessPage"));
const SettlementReconciliationPage = lazy(() => import("../features/superadmin/settlements/SettlementReconciliationPage"));
const RefundRequestsPage = lazy(() => import("../features/superadmin/refunds/RefundRequestsPage"));
const WebhookReplayPage = lazy(() => import("../features/superadmin/webhooks/WebhookReplayPage"));
const ReceiptDeliveryPage = lazy(() => import("../features/superadmin/receipts/ReceiptDeliveryPage"));
const KYCAlertsPage = lazy(() => import("../features/superadmin/kyc/KYCAlertsPage"));
const FCRAReviewPage = lazy(() => import("../features/fcra/FCRAReviewPage"));
const FCRAStatusPage = lazy(() => import("../features/fcra/FCRAStatusPage"));
const DPDPRetentionPage = lazy(() => import("../features/superadmin/privacy/DPDPRetentionPage"));
const LegalDocumentsPage = lazy(() => import("../features/superadmin/privacy/LegalDocumentsPage"));
const ChatbotKnowledgePage = lazy(() => import("../features/superadmin/chatbot/ChatbotKnowledgePage"));

const LandingPage = lazy(() => import("../features/public/LandingPage"));
const NotificationsPage = lazy(() => import("../features/notifications/NotificationsPage"));
const UserSupportPage = lazy(() => import("../features/support/UserSupportPage"));
const AdminSupportPage = lazy(() => import("../features/superadmin/support/AdminSupportPage"));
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
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm font-semibold text-slate-600">
          Loading page...
        </div>
      }
    >
      <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/ledger" element={<PublicLedgerPage />} />
      <Route path="/campaigns/:campaignId" element={<PublicCampaignDetailPage />} />
      <Route path="/legal/:slug" element={<LegalPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<RequestPasswordResetPage />} />
      <Route path="/reset-password/" element={<ResetPasswordPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />

      <Route element={<ProtectedRoute allowedRoles={["NORMAL_USER"]} />}>
        <Route path="/user" element={<UserLayout />}>
          <Route index element={<Navigate to="/user/dashboard" replace />} />
          <Route path="dashboard" element={<UserDashboardPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="privacy" element={<PrivacyRightsPage />} />
          <Route path="notifications" element={<NotificationsPage />} />
          <Route path="fcra-verifications" element={<FCRAStatusPage />} />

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
          <Route path="documents" element={<CharityDocumentsPage />} />
          <Route path="campaigns" element={<CharityCampaignsPage />} />
          <Route
            path="campaigns/create"
            element={<CreateCharityCampaignPage />}
          />
          <Route
            path="campaigns/:campaignId/edit"
            element={<CreateCharityCampaignPage />}
          />
          <Route path="donations" element={<CharityDonationHistoryPage />} />
          <Route path="payouts" element={<CharityPayoutLedgerPage />} />
          <Route path="refunds" element={<CharityRefundRequestsPage />} />
          <Route path="tax-compliance" element={<CharityTaxCompliancePage />} />
          <Route path="kyc-alerts" element={<CharityKYCAlertsPage />} />
          <Route path="fcra-verifications" element={<FCRAReviewPage />} />
          <Route path="dpdp-retention" element={<DPDPRetentionPage />} />
          <Route path="legal-documents" element={<LegalDocumentsPage />} />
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
          <Route path="dashboard" element={<RoleDashboardPage />} />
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
          <Route path="reports" element={<AdvancedReportsPage />} />
          <Route path="launch-readiness" element={<ProductionReadinessPage />} />
          <Route path="settlements" element={<SettlementReconciliationPage />} />
          <Route path="refunds" element={<RefundRequestsPage />} />
          <Route path="webhooks" element={<WebhookReplayPage />} />
          <Route path="receipts" element={<ReceiptDeliveryPage />} />
          <Route path="kyc-alerts" element={<KYCAlertsPage />} />
          <Route path="fcra-verifications" element={<FCRAReviewPage />} />
          <Route path="chatbot-knowledge" element={<ChatbotKnowledgePage />} />
        </Route>
      </Route>

      <Route path="/notifications" element={<Navigate to="/user/notifications" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

export default AppRoutes;
