import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../features/auth/application/auth_controller.dart';
import '../features/auth/presentation/login_page.dart';
import '../features/auth/presentation/session_page.dart';
import '../features/admin/presentation/admin_analytics_page.dart';
import '../features/admin/presentation/admin_reports_page.dart';
import '../features/admin/presentation/admin_approvals_page.dart';
import '../features/admin/presentation/admin_audit_page.dart';
import '../features/admin/presentation/admin_dashboard_page.dart';
import '../features/admin/presentation/admin_fraud_page.dart';
import '../features/admin/presentation/admin_fraud_risk_profiles_page.dart';
import '../features/admin/presentation/admin_fraud_rules_page.dart';
import '../features/admin/presentation/admin_review_queue_page.dart';
import '../features/admin/presentation/admin_notification_ops_page.dart';
import '../features/admin/presentation/admin_operational_health_page.dart';
import '../features/campaigns/data/campaign_models.dart';
import '../features/campaigns/presentation/charity_campaign_form_page.dart';
import '../features/campaigns/presentation/charity_campaigns_page.dart';
import '../features/campaigns/presentation/campaign_detail_page.dart';
import '../features/campaigns/presentation/campaigns_page.dart';
import '../features/campaigns/presentation/campaign_impact_updates_page.dart';
import '../features/campaigns/presentation/campaign_subscriptions_page.dart';
import '../features/chatbot/presentation/chatbot_page.dart';
import '../features/payments/presentation/campaign_donation_page.dart';
import '../features/payments/presentation/direct_donation_page.dart';
import '../features/charities/presentation/charities_page.dart';
import '../features/charities/presentation/charity_detail_page.dart';
import '../features/charities/presentation/charity_impact_dashboard_page.dart';
import '../features/charities/presentation/charity_payout_page.dart';
import '../features/charities/presentation/charity_profile_page.dart';
import '../features/charities/presentation/charity_verification_documents_page.dart';
import '../features/charities/presentation/saved_charities_page.dart';
import '../features/donor/presentation/donor_dashboard_page.dart';
import '../features/donor/presentation/donor_analytics_page.dart';
import '../features/donor/data/donor_dashboard_models.dart';
import '../features/donations/presentation/donation_history_page.dart';
import '../features/donations/presentation/recurring_donations_page.dart';
import '../features/fcra/presentation/fcra_page.dart';
import '../features/donations/presentation/donation_reminders_page.dart';
import '../features/donations/presentation/refund_requests_page.dart';
import '../features/home/presentation/landing_page.dart';
import '../features/help_requests/presentation/my_help_requests_page.dart';
import '../features/help_requests/presentation/public_help_requests_page.dart';
import '../features/help_requests/presentation/create_help_request_page.dart';
import '../features/help_requests/presentation/help_request_documents_page.dart';
import '../features/impact/presentation/impact_report_page.dart';
import '../features/ledger/data/ledger_models.dart';
import '../features/ledger/presentation/public_ledger_detail_page.dart';
import '../features/ledger/presentation/public_ledger_page.dart';
import '../features/notifications/presentation/notifications_page.dart';
import '../features/profile/presentation/profile_page.dart';
import '../features/shell/presentation/role_home_page.dart';
import '../features/settings/presentation/language_settings_page.dart';
import '../features/settings/presentation/legal_page.dart';
import '../features/settings/presentation/privacy_rights_page.dart';

bool isSuperAdminOnlyPath(String location) =>
    location.startsWith('/superadmin/fraud') ||
    location.startsWith('/superadmin/fraud-rules') ||
    location.startsWith('/superadmin/audit-logs') ||
    location.startsWith('/superadmin/analytics') ||
    location.startsWith('/superadmin/notifications');

final appRouterProvider = Provider<GoRouter>((ref) {
  final refresh = ValueNotifier<int>(0);
  ref.listen(authControllerProvider, (previous, next) {
    refresh.value++;
  });
  ref.onDispose(refresh.dispose);

  final router = GoRouter(
    initialLocation: '/',
    refreshListenable: refresh,
    redirect: (context, state) {
      final authState = ref.read(authControllerProvider);
      final location = state.matchedLocation;
      final isCharityWorkspace =
          location == '/charity' || location.startsWith('/charity/');
      final isSuperAdminWorkspace =
          location == '/superadmin' || location.startsWith('/superadmin/');
      final isSuperAdminOnlyWorkspace = isSuperAdminOnlyPath(location);
      final isUserWorkspace =
          location == '/user' || location.startsWith('/user/');
      final isCampaignDonation =
          location.startsWith('/campaigns/') && location.endsWith('/donate');
      final isDirectDonation =
          (location.startsWith('/charities/') ||
              location.startsWith('/help-requests/')) &&
          location.endsWith('/donate');
      final isChatbot = location == '/chatbot';
      final isProtected =
          isUserWorkspace ||
          isCharityWorkspace ||
          isSuperAdminWorkspace ||
          isCampaignDonation ||
          isDirectDonation ||
          isChatbot;
      final isAuthPage = location == '/login' || location == '/session';
      final requiredRole = isCharityWorkspace
          ? 'CHARITY'
          : isSuperAdminWorkspace
          ? 'ADMIN'
          : isUserWorkspace
          ? 'NORMAL_USER'
          : null;

      if (authState.status == AuthStatus.authenticated && isAuthPage) {
        return roleHomePath(authState.user!.role);
      }

      if (isProtected && authState.status != AuthStatus.authenticated) {
        return '/login';
      }

      if (requiredRole != null &&
          authState.status == AuthStatus.authenticated) {
        final role = authState.user!.role;
        if (isSuperAdminOnlyWorkspace && role != 'SUPERADMIN') {
          return '/superadmin/approvals';
        }
        final allowed = requiredRole == 'ADMIN'
            ? role == 'SUPERADMIN' || role == 'VERIFICATION_OFFICER'
            : role == requiredRole;
        if (!allowed) return roleHomePath(role);
      }

      return null;
    },
    routes: [
      GoRoute(path: '/', builder: (context, state) => const LandingPage()),
      GoRoute(
        path: '/charities',
        builder: (context, state) => const CharitiesPage(),
      ),
      GoRoute(
        path: '/charities/:charityId',
        builder: (context, state) => CharityDetailPage(
          charityId: int.parse(state.pathParameters['charityId']!),
        ),
      ),
      GoRoute(
        path: '/charities/:charityId/donate',
        builder: (context, state) => DirectDonationPage(
          targetId: int.parse(state.pathParameters['charityId']!),
          targetType: DirectDonationTargetType.charity,
        ),
      ),
      GoRoute(
        path: '/campaigns',
        builder: (context, state) => const CampaignsPage(),
      ),
      GoRoute(
        path: '/campaigns/:campaignId',
        builder: (context, state) => CampaignDetailPage(
          campaignId: int.parse(state.pathParameters['campaignId']!),
          initialCampaign: state.extra is CampaignSummary
              ? state.extra as CampaignSummary
              : null,
        ),
      ),
      GoRoute(
        path: '/campaigns/:campaignId/donate',
        builder: (context, state) => CampaignDonationPage(
          campaignId: int.parse(state.pathParameters['campaignId']!),
          initialCampaign: state.extra is CampaignSummary
              ? state.extra as CampaignSummary
              : null,
        ),
      ),
      GoRoute(
        path: '/ledger',
        builder: (context, state) => const PublicLedgerPage(),
      ),
      GoRoute(
        path: '/help-requests',
        builder: (context, state) => const PublicHelpRequestsPage(),
      ),
      GoRoute(
        path: '/help-requests/:requestId',
        builder: (context, state) => PublicHelpRequestsPage(
          requestId: int.parse(state.pathParameters['requestId']!),
        ),
      ),
      GoRoute(
        path: '/help-requests/:requestId/donate',
        builder: (context, state) => DirectDonationPage(
          targetId: int.parse(state.pathParameters['requestId']!),
          targetType: DirectDonationTargetType.helpRequest,
          initialHelpRequest: state.extra is HelpRequestSummary
              ? state.extra as HelpRequestSummary
              : null,
        ),
      ),
      GoRoute(
        path: '/ledger/:transactionId',
        builder: (context, state) => PublicLedgerDetailPage(
          transactionId: state.pathParameters['transactionId']!,
          initialEntry: state.extra is PublicLedgerEntry
              ? state.extra as PublicLedgerEntry
              : null,
        ),
      ),
      GoRoute(
        path: '/impact',
        builder: (context, state) => const ImpactReportPage(),
      ),
      GoRoute(
        path: '/legal/:slug',
        builder: (context, state) =>
            LegalPage(slug: state.pathParameters['slug'] ?? 'privacy'),
      ),
      GoRoute(
        path: '/language',
        builder: (context, state) => const LanguageSettingsPage(),
      ),
      GoRoute(path: '/login', builder: (context, state) => const LoginPage()),
      GoRoute(
        path: '/session',
        builder: (context, state) => const SessionPage(),
      ),
      GoRoute(path: '/user', redirect: (context, state) => '/user/dashboard'),
      GoRoute(
        path: '/user/dashboard',
        builder: (context, state) => const DonorDashboardPage(),
      ),
      GoRoute(
        path: '/user/donations',
        builder: (context, state) => const DonationHistoryPage(),
      ),
      GoRoute(
        path: '/user/analytics',
        builder: (context, state) => const DonorAnalyticsPage(),
      ),
      GoRoute(
        path: '/user/refund-requests',
        builder: (context, state) => const RefundRequestsPage(),
      ),
      GoRoute(
        path: '/user/recurring-donations',
        builder: (context, state) => const RecurringDonationsPage(),
      ),
      GoRoute(
        path: '/user/donation-reminders',
        builder: (context, state) => const DonationRemindersPage(),
      ),
      GoRoute(
        path: '/user/fcra-verifications',
        builder: (context, state) => const FCRAPage(),
      ),
      GoRoute(
        path: '/user/campaign-subscriptions',
        builder: (context, state) => const CampaignSubscriptionsPage(),
      ),
      GoRoute(
        path: '/user/saved-charities',
        builder: (context, state) => const SavedCharitiesPage(),
      ),
      GoRoute(
        path: '/user/profile',
        builder: (context, state) => const ProfilePage(),
      ),
      GoRoute(
        path: '/user/privacy',
        builder: (context, state) => const PrivacyRightsPage(),
      ),
      GoRoute(
        path: '/chatbot',
        builder: (context, state) => const ChatbotPage(),
      ),
      GoRoute(
        path: '/user/notifications',
        builder: (context, state) => const NotificationsPage(),
      ),
      GoRoute(
        path: '/user/help-requests',
        builder: (context, state) => const MyHelpRequestsPage(),
      ),
      GoRoute(
        path: '/user/help-requests/create',
        builder: (context, state) => const CreateHelpRequestPage(),
      ),
      GoRoute(
        path: '/user/help-requests/:requestId/documents',
        builder: (context, state) => HelpRequestDocumentsPage(
          requestId: int.parse(state.pathParameters['requestId']!),
        ),
      ),
      GoRoute(
        path: '/charity',
        redirect: (context, state) => '/charity/dashboard',
      ),
      GoRoute(
        path: '/charity/dashboard',
        builder: (context, state) => const RoleHomePage(role: 'CHARITY'),
      ),
      GoRoute(
        path: '/charity/profile',
        builder: (context, state) => const CharityProfilePage(),
      ),
      GoRoute(
        path: '/charity/verification-documents',
        builder: (context, state) => const CharityVerificationDocumentsPage(),
      ),
      GoRoute(
        path: '/charity/campaigns',
        builder: (context, state) => const CharityCampaignsPage(),
      ),
      GoRoute(
        path: '/charity/payouts',
        builder: (context, state) => const CharityPayoutPage(),
      ),
      GoRoute(
        path: '/charity/impact-dashboard',
        builder: (context, state) => const CharityImpactDashboardPage(),
      ),
      GoRoute(
        path: '/charity/campaigns/create',
        builder: (context, state) => const CharityCampaignFormPage(),
      ),
      GoRoute(
        path: '/charity/campaigns/:campaignId/edit',
        builder: (context, state) => CharityCampaignFormPage(
          campaignId: int.parse(state.pathParameters['campaignId']!),
        ),
      ),
      GoRoute(
        path: '/charity/campaigns/:campaignId/impact-updates',
        builder: (context, state) => CampaignImpactUpdatesPage(
          campaignId: int.parse(state.pathParameters['campaignId']!),
        ),
      ),
      GoRoute(
        path: '/charity/fcra-verifications',
        builder: (context, state) => const FCRAPage(),
      ),
      GoRoute(
        path: '/superadmin',
        redirect: (context, state) => '/superadmin/dashboard',
      ),
      GoRoute(
        path: '/superadmin/dashboard',
        builder: (context, state) => const AdminDashboardPage(),
      ),
      GoRoute(
        path: '/superadmin/approvals',
        builder: (context, state) => const AdminApprovalsPage(),
      ),
      GoRoute(
        path: '/superadmin/review-queue',
        builder: (context, state) => const AdminReviewQueuePage(),
      ),
      GoRoute(
        path: '/superadmin/fraud',
        builder: (context, state) => const AdminFraudPage(),
      ),
      GoRoute(
        path: '/superadmin/fraud-risk-profiles',
        builder: (context, state) => const AdminFraudRiskProfilesPage(),
      ),
      GoRoute(
        path: '/superadmin/fraud-rules',
        builder: (context, state) => const AdminFraudRulesPage(),
      ),
      GoRoute(
        path: '/superadmin/audit-logs',
        builder: (context, state) => const AdminAuditPage(),
      ),
      GoRoute(
        path: '/superadmin/analytics',
        builder: (context, state) => const AdminAnalyticsPage(),
      ),
      GoRoute(
        path: '/superadmin/reports',
        builder: (context, state) => const AdminReportsPage(),
      ),
      GoRoute(
        path: '/superadmin/notifications',
        builder: (context, state) => const AdminNotificationOpsPage(),
      ),
      GoRoute(
        path: '/superadmin/health',
        builder: (context, state) => const AdminOperationalHealthPage(),
      ),
      GoRoute(
        path: '/superadmin/fcra-verifications',
        builder: (context, state) => const FCRAPage(),
      ),
    ],
  );

  ref.onDispose(router.dispose);
  return router;
});
