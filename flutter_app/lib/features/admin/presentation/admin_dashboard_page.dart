import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../auth/application/auth_controller.dart';
import '../../../core/widgets/workspace_overflow_menu.dart';
import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminDashboardPage extends ConsumerStatefulWidget {
  const AdminDashboardPage({super.key});

  @override
  ConsumerState<AdminDashboardPage> createState() => _AdminDashboardPageState();
}

class _AdminDashboardPageState extends ConsumerState<AdminDashboardPage> {
  AdminOverview? _overview;
  PendingApprovals? _pending;
  List<AdminActivity> _activity = const [];
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  Future<void> _load() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final repository = ref.read(adminRepositoryProvider);
      final values = await Future.wait<Object>([
        repository.loadOverview(),
        repository.loadPendingApprovals(),
        repository.loadRecentActivity(),
      ]);
      if (!mounted) return;
      setState(() {
        _overview = values[0] as AdminOverview;
        _pending = values[1] as PendingApprovals;
        _activity = values[2] as List<AdminActivity>;
        _loading = false;
      });
    } on AdminFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authControllerProvider).user;
    final isSuperAdmin = user?.role == 'SUPERADMIN';
    final isCompact = MediaQuery.sizeOf(context).width < 760;
    final overview = _overview;
    final pending = _pending;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Administration overview'),
        actions: [
          if (isCompact)
            WorkspaceOverflowMenu(
              entries: [
                const WorkspaceMenuEntry(
                  value: '/superadmin/approvals',
                  label: 'Approval queues',
                  icon: Icons.verified_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/superadmin/review-queue',
                  label: 'Reviewer SLA queue',
                  icon: Icons.schedule_outlined,
                ),
                const WorkspaceMenuEntry(
                  value: '/superadmin/health',
                  label: 'Operational health',
                  icon: Icons.monitor_heart_outlined,
                ),
                if (isSuperAdmin) ...[
                  const WorkspaceMenuEntry(
                    value: '/superadmin/analytics',
                    label: 'Analytics',
                    icon: Icons.insights_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/superadmin/fraud',
                    label: 'Fraud alerts',
                    icon: Icons.shield_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/superadmin/notifications',
                    label: 'Notification operations',
                    icon: Icons.notifications_active_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/superadmin/audit-logs',
                    label: 'Audit logs',
                    icon: Icons.receipt_long_outlined,
                  ),
                ],
              ],
              onSelected: context.go,
            )
          else ...[
            IconButton(
              tooltip: 'Approval queues',
              onPressed: () => context.go('/superadmin/approvals'),
              icon: const Icon(Icons.verified_outlined),
            ),
            IconButton(
              tooltip: 'Reviewer SLA queue',
              onPressed: () => context.go('/superadmin/review-queue'),
              icon: const Icon(Icons.schedule_outlined),
            ),
            IconButton(
              tooltip: 'Operational health',
              onPressed: () => context.go('/superadmin/health'),
              icon: const Icon(Icons.monitor_heart_outlined),
            ),
            if (isSuperAdmin)
              IconButton(
                tooltip: 'Analytics',
                onPressed: () => context.go('/superadmin/analytics'),
                icon: const Icon(Icons.insights_outlined),
              ),
            if (isSuperAdmin)
              IconButton(
                tooltip: 'Fraud alerts',
                onPressed: () => context.go('/superadmin/fraud'),
                icon: const Icon(Icons.shield_outlined),
              ),
            if (isSuperAdmin)
              IconButton(
                tooltip: 'Notification operations',
                onPressed: () => context.go('/superadmin/notifications'),
                icon: const Icon(Icons.notifications_active_outlined),
              ),
            if (isSuperAdmin)
              IconButton(
                tooltip: 'Audit logs',
                onPressed: () => context.go('/superadmin/audit-logs'),
                icon: const Icon(Icons.receipt_long_outlined),
              ),
          ],
          IconButton(
            tooltip: 'Refresh overview',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
          IconButton(
            tooltip: 'Sign out',
            onPressed: () async {
              await ref.read(authControllerProvider.notifier).logout();
              if (context.mounted) context.go('/');
            },
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: _loading && overview == null
                    ? const Padding(
                        padding: EdgeInsets.symmetric(vertical: 96),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Review platform health and action queues.',
                            style: Theme.of(context).textTheme.headlineSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Administration metrics and approvals are loaded from the protected Django dashboard APIs.',
                            style: Theme.of(context).textTheme.bodyLarge
                                ?.copyWith(
                                  color: Colors.blueGrey.shade700,
                                  height: 1.45,
                                ),
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 16),
                            _ErrorBanner(message: _error!, onRetry: _load),
                          ],
                          if (overview != null) ...[
                            const SizedBox(height: 22),
                            _OverviewGrid(overview: overview),
                          ],
                          if (pending != null) ...[
                            const SizedBox(height: 22),
                            _PendingApprovalsCard(pending: pending),
                          ],
                          const SizedBox(height: 22),
                          _AdminModules(isSuperAdmin: isSuperAdmin),
                          const SizedBox(height: 22),
                          _RecentActivityCard(activity: _activity),
                        ],
                      ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _OverviewGrid extends StatelessWidget {
  const _OverviewGrid({required this.overview});

  final AdminOverview overview;

  @override
  Widget build(BuildContext context) {
    final items = [
      ('Users', '${overview.totalUsers}', Icons.people_outline),
      (
        'Approved charities',
        '${overview.approvedCharities}',
        Icons.business_outlined,
      ),
      (
        'Active campaigns',
        '${overview.activeCampaigns}',
        Icons.campaign_outlined,
      ),
      (
        'Pending requests',
        '${overview.pendingHelpRequests}',
        Icons.pending_actions_outlined,
      ),
      (
        'Successful donations',
        '${overview.totalDonations}',
        Icons.payments_outlined,
      ),
      (
        'Open fraud alerts',
        '${overview.openFraudAlerts}',
        Icons.shield_outlined,
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 900
            ? 3
            : constraints.maxWidth >= 560
            ? 2
            : 1;
        final width = (constraints.maxWidth - ((columns - 1) * 12)) / columns;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final item in items)
              SizedBox(
                width: width,
                child: Card(
                  margin: EdgeInsets.zero,
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Row(
                      children: [
                        Icon(
                          item.$3,
                          color: Theme.of(context).colorScheme.primary,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                item.$1,
                                style: Theme.of(context).textTheme.bodySmall,
                              ),
                              const SizedBox(height: 4),
                              Text(
                                item.$2,
                                style: Theme.of(context).textTheme.headlineSmall
                                    ?.copyWith(fontWeight: FontWeight.w800),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _PendingApprovalsCard extends StatelessWidget {
  const _PendingApprovalsCard({required this.pending});

  final PendingApprovals pending;

  @override
  Widget build(BuildContext context) {
    final items = [
      (
        'Charity registrations',
        pending.pendingCharities,
        Icons.business_outlined,
      ),
      ('Campaigns', pending.pendingCampaigns, Icons.campaign_outlined),
      (
        'Help requests',
        pending.pendingHelpRequests,
        Icons.volunteer_activism_outlined,
      ),
    ];
    return Card(
      color: Theme.of(context).colorScheme.primaryContainer,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(
                  Icons.rule_folder_outlined,
                  color: Theme.of(context).colorScheme.primary,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    '${pending.totalPendingApprovals} items need review',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                TextButton(
                  onPressed: () => context.go('/superadmin/approvals'),
                  child: const Text('Open queues'),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                for (final item in items)
                  Chip(
                    avatar: Icon(item.$3, size: 18),
                    label: Text('${item.$1}: ${item.$2}'),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _AdminModules extends StatelessWidget {
  const _AdminModules({required this.isSuperAdmin});

  final bool isSuperAdmin;

  @override
  Widget build(BuildContext context) {
    final modules = [
      _AdminModule(
        'Approval queues',
        'Review charities, campaigns, and help requests.',
        Icons.verified_outlined,
        '/superadmin/approvals',
      ),
      if (isSuperAdmin)
        _AdminModule(
          'Fraud monitoring',
          'Review risk alerts and record resolutions.',
          Icons.shield_outlined,
          '/superadmin/fraud',
        ),
      if (isSuperAdmin)
        _AdminModule(
          'Audit logs',
          'Inspect privileged actions and targets.',
          Icons.receipt_long_outlined,
          '/superadmin/audit-logs',
        ),
      if (isSuperAdmin)
        _AdminModule(
          'Analytics',
          'Review donations, trends, and status breakdowns.',
          Icons.insights_outlined,
          '/superadmin/analytics',
        ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 760 ? 2 : 1;
        final width = (constraints.maxWidth - ((columns - 1) * 12)) / columns;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final module in modules)
              SizedBox(
                width: width,
                child: Card(
                  margin: EdgeInsets.zero,
                  child: InkWell(
                    onTap: () => context.go(module.path),
                    borderRadius: BorderRadius.circular(12),
                    child: Padding(
                      padding: const EdgeInsets.all(18),
                      child: Row(
                        children: [
                          Icon(
                            module.icon,
                            color: Theme.of(context).colorScheme.primary,
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  module.title,
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w800,
                                  ),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  module.description,
                                  style: TextStyle(
                                    color: Colors.blueGrey.shade700,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const Icon(Icons.arrow_forward_ios, size: 15),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _AdminModule {
  const _AdminModule(this.title, this.description, this.icon, this.path);

  final String title;
  final String description;
  final IconData icon;
  final String path;
}

class _RecentActivityCard extends StatelessWidget {
  const _RecentActivityCard({required this.activity});

  final List<AdminActivity> activity;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Recent platform activity',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 12),
            if (activity.isEmpty)
              Text(
                'No recent activity available.',
                style: TextStyle(color: Colors.blueGrey.shade700),
              )
            else
              for (final item in activity)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const CircleAvatar(child: Icon(Icons.bolt_outlined)),
                  title: Text(
                    item.title,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  subtitle: Text(item.description),
                  trailing: Text(
                    _formatDate(item.createdAt),
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
          ],
        ),
      ),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Theme.of(context).colorScheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(
              Icons.error_outline,
              color: Theme.of(context).colorScheme.error,
            ),
            const SizedBox(width: 10),
            Expanded(child: Text(message)),
            TextButton(onPressed: onRetry, child: const Text('Retry')),
          ],
        ),
      ),
    );
  }
}

String _formatDate(DateTime? value) {
  if (value == null) return '—';
  return '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}';
}
