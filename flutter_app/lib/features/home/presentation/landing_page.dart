import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/config/app_config.dart';
import '../../../core/localization/app_localizations.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/language_button.dart';

class LandingPage extends StatelessWidget {
  const LandingPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 960),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const _BrandHeader(),
                  const SizedBox(height: 56),
                  LayoutBuilder(
                    builder: (context, constraints) {
                      final isWide = constraints.maxWidth >= 700;
                      final heroCopy = _HeroCopy(isWide: isWide);
                      const trustCard = _TrustCard();

                      if (isWide) {
                        return Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(child: heroCopy),
                            const SizedBox(width: 24),
                            const Expanded(child: trustCard),
                          ],
                        );
                      }

                      return Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          heroCopy,
                          const SizedBox(height: 24),
                          trustCard,
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 28),
                  const _FoundationCard(),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _BrandHeader extends StatelessWidget {
  const _BrandHeader();

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;

    return Semantics(
      container: true,
      header: true,
      label: AppConfig.appName,
      child: Row(
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: colorScheme.primary,
              borderRadius: BorderRadius.circular(14),
            ),
            child: const Icon(Icons.volunteer_activism, color: Colors.white),
          ),
          const SizedBox(width: 12),
          Text(
            AppConfig.appName,
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
              fontWeight: FontWeight.w800,
              letterSpacing: -0.4,
            ),
          ),
          const Spacer(),
          const LanguageButton(),
        ],
      ),
    );
  }
}

class _HeroCopy extends StatelessWidget {
  const _HeroCopy({required this.isWide});

  final bool isWide;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    final l10n = context.l10n;

    return Padding(
      padding: EdgeInsets.only(top: isWide ? 28 : 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.t('trusted_giving'),
            style: textTheme.displaySmall?.copyWith(
              fontWeight: FontWeight.w800,
              height: 1.08,
              letterSpacing: -1.2,
            ),
          ),
          const SizedBox(height: 18),
          Text(
            l10n.t('landing_description'),
            style: textTheme.bodyLarge?.copyWith(
              color: Colors.blueGrey.shade700,
              height: 1.55,
            ),
          ),
          const SizedBox(height: 28),
          FilledButton.icon(
            onPressed: () => context.go('/login'),
            icon: const Icon(Icons.arrow_forward),
            label: Text(l10n.t('continue_sign_in')),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/charities'),
            icon: const Icon(Icons.volunteer_activism_outlined),
            label: Text(l10n.t('explore_charities')),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/campaigns'),
            icon: const Icon(Icons.campaign_outlined),
            label: Text(l10n.t('explore_campaigns')),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/help-requests'),
            icon: const Icon(Icons.volunteer_activism_outlined),
            label: const Text('Explore verified help requests'),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/ledger'),
            icon: const Icon(Icons.receipt_long_outlined),
            label: Text(l10n.t('view_public_ledger')),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/impact'),
            icon: const Icon(Icons.insights_outlined),
            label: Text(l10n.t('see_impact_report')),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/legal/privacy'),
            icon: const Icon(Icons.privacy_tip_outlined),
            label: const Text('Privacy notice'),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/legal/grievance'),
            icon: const Icon(Icons.support_agent_outlined),
            label: const Text('Grievance support'),
          ),
        ],
      ),
    );
  }
}

class _TrustCard extends StatelessWidget {
  const _TrustCard();

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final l10n = context.l10n;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                color: colorScheme.primaryContainer,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Icon(
                Icons.verified_user_outlined,
                color: colorScheme.onPrimaryContainer,
              ),
            ),
            const SizedBox(height: 24),
            Text(
              l10n.t('clearer_path'),
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 12),
            Text(
              l10n.t('landing_trust'),
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: Colors.blueGrey.shade700,
                height: 1.55,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _FoundationCard extends StatelessWidget {
  const _FoundationCard();

  @override
  Widget build(BuildContext context) {
    final l10n = context.l10n;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Wrap(
          spacing: 10,
          runSpacing: 10,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              l10n.t('flutter_foundation'),
              style: Theme.of(
                context,
              ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w800),
            ),
            _FoundationChip(label: l10n.t('django_api_ready')),
            _FoundationChip(label: l10n.t('secure_token_storage')),
            _FoundationChip(label: l10n.t('feature_routing_ready')),
          ],
        ),
      ),
    );
  }
}

class _FoundationChip extends StatelessWidget {
  const _FoundationChip({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Chip(
      avatar: const Icon(Icons.check_circle_outline, size: 18),
      label: Text(label),
      side: BorderSide.none,
      backgroundColor: AppTheme.pageBackground,
    );
  }
}
