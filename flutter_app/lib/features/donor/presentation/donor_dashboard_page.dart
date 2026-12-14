import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/localization/app_localizations.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/language_button.dart';
import '../../../core/widgets/workspace_overflow_menu.dart';
import '../../auth/application/auth_controller.dart';
import '../application/donor_dashboard_provider.dart';
import '../data/donor_dashboard_models.dart';

class DonorDashboardPage extends ConsumerWidget {
  const DonorDashboardPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final dashboard = ref.watch(donorDashboardProvider);
    final isCompact = MediaQuery.sizeOf(context).width < 700;
    final l10n = context.l10n;

    return Scaffold(
      appBar: AppBar(
        title: const Text('HopeLedger'),
        actions: [
          if (isCompact)
            WorkspaceOverflowMenu(
              entries: [
                WorkspaceMenuEntry(
                  value: '/user/profile',
                  label: l10n.t('profile_settings'),
                  icon: Icons.account_circle_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/chatbot',
                  label: 'Ask HopeLedger',
                  icon: Icons.chat_bubble_outline,
                ),
                const WorkspaceMenuEntry(
                  value: '/user/privacy',
                  label: 'Privacy & data rights',
                  icon: Icons.privacy_tip_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/user/notifications',
                  label: l10n.t('notifications'),
                  icon: Icons.notifications_none_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/user/help-requests',
                  label: l10n.t('my_help_requests'),
                  icon: Icons.assignment_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/campaigns',
                  label: l10n.t('public_campaigns'),
                  icon: Icons.campaign_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/user/donations',
                  label: l10n.t('donation_history'),
                  icon: Icons.receipt_long_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/user/analytics',
                  label: l10n.t('donor_analytics'),
                  icon: Icons.insights_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/user/recurring-donations',
                  label: l10n.t('recurring_donations'),
                  icon: Icons.autorenew_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/user/saved-charities',
                  label: 'Saved charities',
                  icon: Icons.bookmark_border,
                ),
                const WorkspaceMenuEntry(
                  value: '/user/donation-reminders',
                  label: 'Donation reminders',
                  icon: Icons.notifications_active_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/user/fcra-verifications',
                  label: 'FCRA donation status',
                  icon: Icons.public_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/user/campaign-subscriptions',
                  label: 'Campaign updates',
                  icon: Icons.campaign_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/user/refund-requests',
                  label: 'Refund & dispute requests',
                  icon: Icons.currency_exchange_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/help-requests',
                  label: 'Verified help requests',
                  icon: Icons.volunteer_activism_outlined,
                ),
                WorkspaceMenuEntry(
                  value: '/ledger',
                  label: l10n.t('public_ledger'),
                  icon: Icons.public_outlined,
                ),
              ],
              onSelected: context.go,
            )
          else ...[
            IconButton(
              tooltip: l10n.t('profile_settings'),
              onPressed: () => context.go('/user/profile'),
              icon: const Icon(Icons.account_circle_outlined),
            ),
            IconButton(
              tooltip: 'Ask HopeLedger',
              onPressed: () => context.go('/chatbot'),
              icon: const Icon(Icons.chat_bubble_outline),
            ),
            IconButton(
              tooltip: 'Privacy & data rights',
              onPressed: () => context.go('/user/privacy'),
              icon: const Icon(Icons.privacy_tip_outlined),
            ),
            IconButton(
              tooltip: l10n.t('notifications'),
              onPressed: () => context.go('/user/notifications'),
              icon: const Icon(Icons.notifications_none_outlined),
            ),
            IconButton(
              tooltip: l10n.t('my_help_requests'),
              onPressed: () => context.go('/user/help-requests'),
              icon: const Icon(Icons.assignment_outlined),
            ),
            IconButton(
              tooltip: l10n.t('public_campaigns'),
              onPressed: () => context.go('/campaigns'),
              icon: const Icon(Icons.campaign_outlined),
            ),
            IconButton(
              tooltip: l10n.t('donation_history'),
              onPressed: () => context.go('/user/donations'),
              icon: const Icon(Icons.receipt_long_outlined),
            ),
            IconButton(
              tooltip: l10n.t('donor_analytics'),
              onPressed: () => context.go('/user/analytics'),
              icon: const Icon(Icons.insights_outlined),
            ),
            IconButton(
              tooltip: l10n.t('recurring_donations'),
              onPressed: () => context.go('/user/recurring-donations'),
              icon: const Icon(Icons.autorenew_outlined),
            ),
            IconButton(
              tooltip: 'Saved charities',
              onPressed: () => context.go('/user/saved-charities'),
              icon: const Icon(Icons.bookmark_border),
            ),
            IconButton(
              tooltip: 'Donation reminders',
              onPressed: () => context.go('/user/donation-reminders'),
              icon: const Icon(Icons.notifications_active_outlined),
            ),
            IconButton(
              tooltip: 'FCRA donation status',
              onPressed: () => context.go('/user/fcra-verifications'),
              icon: const Icon(Icons.public_outlined),
            ),
            IconButton(
              tooltip: 'Campaign updates',
              onPressed: () => context.go('/user/campaign-subscriptions'),
              icon: const Icon(Icons.campaign_outlined),
            ),
            IconButton(
              tooltip: l10n.t('public_ledger'),
              onPressed: () => context.go('/ledger'),
              icon: const Icon(Icons.public_outlined),
            ),
          ],
          const LanguageButton(),
          IconButton(
            tooltip: l10n.t('sign_out'),
            onPressed: () async {
              await ref.read(authControllerProvider.notifier).logout();
              if (context.mounted) context.go('/');
            },
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: dashboard.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, stackTrace) => _DashboardError(
          message: 'Unable to load your dashboard right now.',
          onRetry: () => ref.invalidate(donorDashboardProvider),
        ),
        data: (data) => _DashboardContent(data: data),
      ),
    );
  }
}

class _DashboardContent extends StatelessWidget {
  const _DashboardContent({required this.data});

  final DonorDashboardData data;

  @override
  Widget build(BuildContext context) {
    final l10n = context.l10n;
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 960),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _WelcomeCard(data: data),
                const SizedBox(height: 24),
                LayoutBuilder(
                  builder: (context, constraints) {
                    final columns = constraints.maxWidth >= 760 ? 4 : 2;
                    final spacing = 14 * (columns - 1);
                    final width = (constraints.maxWidth - spacing) / columns;
                    final stats = [
                      _StatItem(
                        label: l10n.t('total_requests'),
                        value: '${data.helpRequests.length}',
                        icon: Icons.assignment_outlined,
                      ),
                      _StatItem(
                        label: l10n.t('pending_review'),
                        value: '${data.pendingRequests}',
                        icon: Icons.pending_actions_outlined,
                      ),
                      _StatItem(
                        label: l10n.t('verified_requests'),
                        value: '${data.verifiedRequests}',
                        icon: Icons.verified_outlined,
                      ),
                      _StatItem(
                        label: l10n.t('total_donated'),
                        value: _money(data.totalDonated),
                        icon: Icons.volunteer_activism_outlined,
                      ),
                    ];

                    return Wrap(
                      spacing: 14,
                      runSpacing: 14,
                      children: [
                        for (final stat in stats)
                          SizedBox(
                            width: width,
                            child: _StatCard(stat: stat),
                          ),
                      ],
                    );
                  },
                ),
                const SizedBox(height: 24),
                _SectionCard(
                  title: l10n.t('recent_notifications'),
                  icon: Icons.notifications_none_outlined,
                  child: data.notifications.isEmpty
                      ? _EmptyState(text: l10n.t('caught_up'))
                      : Column(
                          children: [
                            for (final notification in data.notifications)
                              _NotificationTile(notification: notification),
                          ],
                        ),
                ),
                const SizedBox(height: 24),
                _SectionCard(
                  title: l10n.t('help_requests_section'),
                  icon: Icons.assignment_outlined,
                  child: data.helpRequests.isEmpty
                      ? _EmptyState(text: l10n.t('help_requests_appear'))
                      : Column(
                          children: [
                            for (final request in data.helpRequests.take(3))
                              _HelpRequestTile(request: request),
                          ],
                        ),
                ),
                const SizedBox(height: 24),
                _SectionCard(
                  title: l10n.t('recent_donations'),
                  icon: Icons.volunteer_activism_outlined,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      data.donations.isEmpty
                          ? _EmptyState(text: l10n.t('donation_history_appear'))
                          : Column(
                              children: [
                                for (final donation in data.donations.take(3))
                                  _DonationTile(donation: donation),
                              ],
                            ),
                      const SizedBox(height: 12),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: OutlinedButton.icon(
                          onPressed: () => context.go('/user/donations'),
                          icon: const Icon(Icons.receipt_long_outlined),
                          label: Text(l10n.t('view_history_receipts')),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: OutlinedButton.icon(
                          onPressed: () => context.go('/user/analytics'),
                          icon: const Icon(Icons.insights_outlined),
                          label: Text(l10n.t('donor_analytics')),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: OutlinedButton.icon(
                          onPressed: () =>
                              context.go('/user/recurring-donations'),
                          icon: const Icon(Icons.autorenew_outlined),
                          label: Text(l10n.t('manage_recurring_donations')),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _WelcomeCard extends StatelessWidget {
  const _WelcomeCard({required this.data});

  final DonorDashboardData data;

  @override
  Widget build(BuildContext context) {
    final l10n = context.l10n;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 650;
            final copy = Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.t('donor_workspace'),
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  l10n.t('donor_giving_description'),
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                    color: Colors.blueGrey.shade700,
                    height: 1.5,
                  ),
                ),
              ],
            );
            final trust = Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.primaryContainer,
                borderRadius: BorderRadius.circular(18),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.shield_outlined, color: AppTheme.primary),
                  const SizedBox(width: 12),
                  Flexible(
                    child: Text(
                      l10n.format(
                        data.verifiedRequests == 1
                            ? 'verified_history_one'
                            : 'verified_history_many',
                        {'count': data.verifiedRequests},
                      ),
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ),
                ],
              ),
            );

            if (isWide) {
              return Row(
                children: [
                  Expanded(child: copy),
                  const SizedBox(width: 24),
                  SizedBox(width: 260, child: trust),
                ],
              );
            }

            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [copy, const SizedBox(height: 20), trust],
            );
          },
        ),
      ),
    );
  }
}

class _StatItem {
  const _StatItem({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;
}

class _StatCard extends StatelessWidget {
  const _StatCard({required this.stat});

  final _StatItem stat;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(stat.icon, color: AppTheme.primary),
            const SizedBox(height: 16),
            Text(
              stat.label,
              style: Theme.of(
                context,
              ).textTheme.labelLarge?.copyWith(color: Colors.blueGrey.shade600),
            ),
            const SizedBox(height: 6),
            Text(
              stat.value,
              style: Theme.of(
                context,
              ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800),
            ),
          ],
        ),
      ),
    );
  }
}

class _SectionCard extends StatelessWidget {
  const _SectionCard({
    required this.title,
    required this.icon,
    required this.child,
  });

  final String title;
  final IconData icon;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: AppTheme.primary),
                const SizedBox(width: 10),
                Text(
                  title,
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                ),
              ],
            ),
            const SizedBox(height: 16),
            child,
          ],
        ),
      ),
    );
  }
}

class _NotificationTile extends StatelessWidget {
  const _NotificationTile({required this.notification});

  final NotificationSummary notification;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(vertical: 12),
      decoration: BoxDecoration(
        color: notification.isRead ? null : AppTheme.pageBackground,
        border: Border(bottom: BorderSide(color: Colors.blueGrey.shade50)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            notification.title,
            style: Theme.of(
              context,
            ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 4),
          Text(notification.message),
          const SizedBox(height: 5),
          Text(
            _date(notification.createdAt),
            style: Theme.of(
              context,
            ).textTheme.bodySmall?.copyWith(color: Colors.blueGrey.shade500),
          ),
        ],
      ),
    );
  }
}

class _HelpRequestTile extends StatelessWidget {
  const _HelpRequestTile({required this.request});

  final HelpRequestSummary request;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Icon(
        request.isUrgent ? Icons.priority_high : Icons.assignment_outlined,
        color: request.isUrgent ? Colors.deepOrange : AppTheme.primary,
      ),
      title: Text(
        request.title,
        style: const TextStyle(fontWeight: FontWeight.w700),
      ),
      subtitle: Text(
        '${request.verificationStatus} · ${_money(request.receivedAmount)} of ${_money(request.requiredAmount)}',
      ),
      trailing: const Icon(Icons.chevron_right),
    );
  }
}

class _DonationTile extends StatelessWidget {
  const _DonationTile({required this.donation});

  final DonationSummary donation;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: const Icon(
        Icons.volunteer_activism_outlined,
        color: AppTheme.primary,
      ),
      title: Text(
        donation.destination,
        style: const TextStyle(fontWeight: FontWeight.w700),
      ),
      subtitle: Text('${donation.status} · ${_date(donation.donatedAt)}'),
      trailing: Text(
        _money(donation.amount),
        style: Theme.of(context).textTheme.titleSmall?.copyWith(
          fontWeight: FontWeight.w800,
          color: AppTheme.primary,
        ),
      ),
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppTheme.pageBackground,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Text(text, textAlign: TextAlign.center),
    );
  }
}

class _DashboardError extends StatelessWidget {
  const _DashboardError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off_outlined, size: 44),
            const SizedBox(height: 12),
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('Try again'),
            ),
          ],
        ),
      ),
    );
  }
}

String _money(double value) => '₹${value.toStringAsFixed(2)}';

String _date(DateTime? value) {
  if (value == null) return 'Recently';
  final day = value.day.toString().padLeft(2, '0');
  final month = value.month.toString().padLeft(2, '0');
  return '$day/$month/${value.year}';
}
