import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../auth/application/auth_controller.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/workspace_overflow_menu.dart';

class RoleHomePage extends ConsumerWidget {
  const RoleHomePage({required this.role, super.key});

  final String role;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(authControllerProvider).user;
    final roleContent = _roleContent(role);
    final isCompact = MediaQuery.sizeOf(context).width < 700;

    if (user == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('HopeLedger'),
        actions: [
          if (isCompact)
            WorkspaceOverflowMenu(
              entries: [
                if (role == 'CHARITY') ...[
                  const WorkspaceMenuEntry(
                    value: '/charity/profile',
                    label: 'Charity profile',
                    icon: Icons.business_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/charity/verification-documents',
                    label: 'Verification documents',
                    icon: Icons.folder_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/charity/campaigns',
                    label: 'Campaigns',
                    icon: Icons.campaign_outlined,
                  ),
                ] else if (role == 'SUPERADMIN' ||
                    role == 'VERIFICATION_OFFICER') ...[
                  const WorkspaceMenuEntry(
                    value: '/superadmin/approvals',
                    label: 'Approval queues',
                    icon: Icons.verified_outlined,
                  ),
                  if (role == 'SUPERADMIN') ...[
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
                      value: '/superadmin/audit-logs',
                      label: 'Audit logs',
                      icon: Icons.receipt_long_outlined,
                    ),
                  ],
                ],
              ],
              onSelected: context.go,
            )
          else ...[
            if (role == 'CHARITY')
              IconButton(
                tooltip: 'Charity profile',
                onPressed: () => context.go('/charity/profile'),
                icon: const Icon(Icons.business_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: 'Verification documents',
                onPressed: () => context.go('/charity/verification-documents'),
                icon: const Icon(Icons.folder_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: 'Campaigns',
                onPressed: () => context.go('/charity/campaigns'),
                icon: const Icon(Icons.campaign_outlined),
              ),
          ],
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
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 960),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(28),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Container(
                            width: 52,
                            height: 52,
                            decoration: BoxDecoration(
                              color: AppTheme.primary,
                              borderRadius: BorderRadius.circular(16),
                            ),
                            child: Icon(roleContent.icon, color: Colors.white),
                          ),
                          const SizedBox(height: 22),
                          Text(
                            roleContent.title,
                            style: Theme.of(context).textTheme.headlineMedium
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Welcome, ${user.displayName}.',
                            style: Theme.of(context).textTheme.titleMedium
                                ?.copyWith(color: AppTheme.primary),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            roleContent.description,
                            style: Theme.of(context).textTheme.bodyLarge
                                ?.copyWith(
                                  color: Colors.blueGrey.shade700,
                                  height: 1.5,
                                ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Workspace modules',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 12),
                  LayoutBuilder(
                    builder: (context, constraints) {
                      final columns = constraints.maxWidth >= 700 ? 3 : 1;
                      final width =
                          (constraints.maxWidth - ((columns - 1) * 16)) /
                          columns;

                      return Wrap(
                        spacing: 16,
                        runSpacing: 16,
                        children: [
                          for (final item in roleContent.modules)
                            SizedBox(width: width, child: _ModuleCard(item)),
                        ],
                      );
                    },
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  _RoleContent _roleContent(String currentRole) {
    switch (currentRole) {
      case 'CHARITY':
        return const _RoleContent(
          title: 'Charity workspace',
          description:
              'Manage your organization profile, campaigns, verification documents, and donation impact from one place.',
          icon: Icons.volunteer_activism_outlined,
          modules: [
            _ModuleItem(Icons.business_outlined, 'Organization profile'),
            _ModuleItem(Icons.campaign_outlined, 'Campaigns'),
            _ModuleItem(Icons.folder_outlined, 'Documents'),
          ],
        );
      case 'SUPERADMIN':
      case 'VERIFICATION_OFFICER':
        return const _RoleContent(
          title: 'Administration workspace',
          description:
              'Review platform activity, verification queues, donations, and audit signals with least-privilege access.',
          icon: Icons.admin_panel_settings_outlined,
          modules: [
            _ModuleItem(Icons.dashboard_outlined, 'Overview'),
            _ModuleItem(Icons.verified_user_outlined, 'Approvals'),
            _ModuleItem(Icons.receipt_long_outlined, 'Audit and reports'),
          ],
        );
      default:
        return const _RoleContent(
          title: 'Donor workspace',
          description:
              'Discover verified charities, support help requests, and follow your giving history transparently.',
          icon: Icons.favorite_border,
          modules: [
            _ModuleItem(Icons.volunteer_activism_outlined, 'Give help'),
            _ModuleItem(Icons.campaign_outlined, 'Campaigns'),
            _ModuleItem(Icons.history, 'Donation history'),
          ],
        );
    }
  }
}

class _RoleContent {
  const _RoleContent({
    required this.title,
    required this.description,
    required this.icon,
    required this.modules,
  });

  final String title;
  final String description;
  final IconData icon;
  final List<_ModuleItem> modules;
}

class _ModuleItem {
  const _ModuleItem(this.icon, this.title);

  final IconData icon;
  final String title;
}

class _ModuleCard extends StatelessWidget {
  const _ModuleCard(this.item);

  final _ModuleItem item;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Row(
          children: [
            Icon(item.icon, color: AppTheme.primary),
            const SizedBox(width: 14),
            Expanded(
              child: Text(
                item.title,
                style: Theme.of(
                  context,
                ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
              ),
            ),
            const Icon(Icons.arrow_forward_ios, size: 15),
          ],
        ),
      ),
    );
  }
}
