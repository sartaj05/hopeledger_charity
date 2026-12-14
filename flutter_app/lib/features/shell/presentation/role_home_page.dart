import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../auth/application/auth_controller.dart';
import '../../../core/localization/app_localizations.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/language_button.dart';
import '../../../core/widgets/workspace_overflow_menu.dart';

class RoleHomePage extends ConsumerWidget {
  const RoleHomePage({required this.role, super.key});

  final String role;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(authControllerProvider).user;
    final l10n = context.l10n;
    final roleContent = _roleContent(role, l10n);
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
                const WorkspaceMenuEntry(
                  value: '/chatbot',
                  label: 'Ask HopeLedger',
                  icon: Icons.chat_bubble_outline,
                ),
                if (role == 'CHARITY') ...[
                  WorkspaceMenuEntry(
                    value: '/charity/profile',
                    label: l10n.t('charity_profile'),
                    icon: Icons.business_outlined,
                  ),
                  WorkspaceMenuEntry(
                    value: '/charity/verification-documents',
                    label: l10n.t('verification_documents'),
                    icon: Icons.folder_outlined,
                  ),
                  WorkspaceMenuEntry(
                    value: '/charity/campaigns',
                    label: l10n.t('campaigns'),
                    icon: Icons.campaign_outlined,
                  ),
                  WorkspaceMenuEntry(
                    value: '/charity/impact-dashboard',
                    label: l10n.t('charity_impact_dashboard'),
                    icon: Icons.insights_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/charity/payouts',
                    label: 'Payout ledger',
                    icon: Icons.account_balance_wallet_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/charity/fcra-verifications',
                    label: 'FCRA donor reviews',
                    icon: Icons.public_outlined,
                  ),
                ] else if (role == 'SUPERADMIN' ||
                    role == 'VERIFICATION_OFFICER') ...[
                  WorkspaceMenuEntry(
                    value: '/superadmin/approvals',
                    label: l10n.t('approval_queues'),
                    icon: Icons.verified_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/superadmin/health',
                    label: 'Operational health',
                    icon: Icons.monitor_heart_outlined,
                  ),
                  const WorkspaceMenuEntry(
                    value: '/superadmin/fcra-verifications',
                    label: 'FCRA donor reviews',
                    icon: Icons.public_outlined,
                  ),
                  if (role == 'SUPERADMIN') ...[
                    WorkspaceMenuEntry(
                      value: '/superadmin/analytics',
                      label: l10n.t('analytics'),
                      icon: Icons.insights_outlined,
                    ),
                    const WorkspaceMenuEntry(
                      value: '/superadmin/reports',
                      label: 'Advanced reports',
                      icon: Icons.file_present_outlined,
                    ),
                    const WorkspaceMenuEntry(
                      value: '/superadmin/notifications',
                      label: 'Notification operations',
                      icon: Icons.notifications_active_outlined,
                    ),
                    WorkspaceMenuEntry(
                      value: '/superadmin/fraud',
                      label: l10n.t('fraud_alerts'),
                      icon: Icons.shield_outlined,
                    ),
                    WorkspaceMenuEntry(
                      value: '/superadmin/audit-logs',
                      label: l10n.t('audit_logs'),
                      icon: Icons.receipt_long_outlined,
                    ),
                  ],
                ],
              ],
              onSelected: context.go,
            )
          else ...[
            IconButton(
              tooltip: 'Ask HopeLedger',
              onPressed: () => context.go('/chatbot'),
              icon: const Icon(Icons.chat_bubble_outline),
            ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: l10n.t('charity_profile'),
                onPressed: () => context.go('/charity/profile'),
                icon: const Icon(Icons.business_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: l10n.t('verification_documents'),
                onPressed: () => context.go('/charity/verification-documents'),
                icon: const Icon(Icons.folder_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: l10n.t('campaigns'),
                onPressed: () => context.go('/charity/campaigns'),
                icon: const Icon(Icons.campaign_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: l10n.t('charity_impact_dashboard'),
                onPressed: () => context.go('/charity/impact-dashboard'),
                icon: const Icon(Icons.insights_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: 'Payout ledger',
                onPressed: () => context.go('/charity/payouts'),
                icon: const Icon(Icons.account_balance_wallet_outlined),
              ),
            if (role == 'CHARITY')
              IconButton(
                tooltip: 'FCRA donor reviews',
                onPressed: () => context.go('/charity/fcra-verifications'),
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
                            l10n.format('welcome_user', {
                              'name': user.displayName,
                            }),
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
                    l10n.t('workspace_modules'),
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

  _RoleContent _roleContent(String currentRole, AppLocalizations l10n) {
    switch (currentRole) {
      case 'CHARITY':
        return _RoleContent(
          title: l10n.t('charity_workspace'),
          description: l10n.t('charity_workspace_description'),
          icon: Icons.volunteer_activism_outlined,
          modules: [
            _ModuleItem(
              Icons.business_outlined,
              l10n.t('organization_profile'),
            ),
            _ModuleItem(Icons.campaign_outlined, l10n.t('campaigns')),
            _ModuleItem(
              Icons.insights_outlined,
              l10n.t('charity_impact_dashboard'),
            ),
            const _ModuleItem(
              Icons.account_balance_wallet_outlined,
              'Payout ledger',
            ),
            _ModuleItem(Icons.folder_outlined, l10n.t('documents')),
          ],
        );
      case 'SUPERADMIN':
      case 'VERIFICATION_OFFICER':
        return _RoleContent(
          title: l10n.t('administration_workspace'),
          description: l10n.t('administration_workspace_description'),
          icon: Icons.admin_panel_settings_outlined,
          modules: [
            _ModuleItem(Icons.dashboard_outlined, l10n.t('overview')),
            _ModuleItem(Icons.verified_user_outlined, l10n.t('approvals')),
            _ModuleItem(Icons.receipt_long_outlined, l10n.t('audit_reports')),
          ],
        );
      default:
        return _RoleContent(
          title: l10n.t('donor_workspace'),
          description: l10n.t('donor_workspace_description'),
          icon: Icons.favorite_border,
          modules: [
            _ModuleItem(Icons.volunteer_activism_outlined, l10n.t('give_help')),
            _ModuleItem(Icons.campaign_outlined, l10n.t('campaigns')),
            _ModuleItem(Icons.history, l10n.t('donation_history')),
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
