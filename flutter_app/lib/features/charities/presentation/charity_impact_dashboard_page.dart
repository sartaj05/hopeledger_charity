import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/app_localizations.dart';
import '../data/charity_impact_dashboard_models.dart';
import '../data/charity_impact_dashboard_repository.dart';

class CharityImpactDashboardPage extends ConsumerStatefulWidget {
  const CharityImpactDashboardPage({super.key});

  @override
  ConsumerState<CharityImpactDashboardPage> createState() =>
      _CharityImpactDashboardPageState();
}

class _CharityImpactDashboardPageState
    extends ConsumerState<CharityImpactDashboardPage> {
  CharityImpactDashboardData? _data;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await ref
          .read(charityImpactDashboardRepositoryProvider)
          .load();
      if (!mounted) return;
      setState(() {
        _data = data;
        _loading = false;
      });
    } on CharityImpactDashboardFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = _data;
    return Scaffold(
      appBar: AppBar(
        title: Text(context.l10n.t('charity_impact_dashboard')),
        actions: [
          IconButton(
            tooltip: context.l10n.t('refresh_charity_impact_dashboard'),
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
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
                constraints: const BoxConstraints(maxWidth: 960),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Impact, evidence, and accountability in one view.',
                      style: Theme.of(context).textTheme.headlineMedium
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Track the progress your donors can see and the evidence your reviewers can verify.',
                      style: TextStyle(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    const SizedBox(height: 20),
                    if (_error != null) ...[
                      _MessageCard(message: _error!, onRetry: _load),
                      const SizedBox(height: 16),
                    ],
                    if (_loading && data == null)
                      const Padding(
                        padding: EdgeInsets.all(48),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (data == null)
                      const Text('No impact dashboard data is available yet.')
                    else ...[
                      _MetricGrid(data: data),
                      const SizedBox(height: 20),
                      _EvidenceCard(data: data),
                      const SizedBox(height: 20),
                      _CampaignsCard(campaigns: data.campaigns),
                    ],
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

class _MetricGrid extends StatelessWidget {
  const _MetricGrid({required this.data});

  final CharityImpactDashboardData data;

  @override
  Widget build(BuildContext context) {
    final items = [
      ('Received', _money(data.totalReceivedAmount), Icons.payments_outlined),
      ('Unique donors', '${data.uniqueDonors}', Icons.people_outline),
      (
        'Successful donations',
        '${data.successfulDonations}',
        Icons.volunteer_activism_outlined,
      ),
      (
        'Reported spend',
        _money(data.reportedSpend),
        Icons.account_balance_wallet_outlined,
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 720 ? 4 : 2;
        final width = (constraints.maxWidth - (columns - 1) * 12) / columns;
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
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        Icon(
                          item.$3,
                          color: Theme.of(context).colorScheme.primary,
                        ),
                        const SizedBox(width: 10),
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
                                style: Theme.of(context).textTheme.titleLarge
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

class _EvidenceCard extends StatelessWidget {
  const _EvidenceCard({required this.data});

  final CharityImpactDashboardData data;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Impact evidence',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 12),
            _EvidenceRow(
              label: 'Published updates',
              value: data.publishedUpdates,
            ),
            _EvidenceRow(
              label: 'Completed milestones',
              value: data.milestonesCompleted,
            ),
            _EvidenceRow(
              label: 'Public consented photos',
              value: data.publicPhotos,
            ),
            _EvidenceRow(label: 'Expense proofs', value: data.expenseProofs),
          ],
        ),
      ),
    );
  }
}

class _EvidenceRow extends StatelessWidget {
  const _EvidenceRow({required this.label, required this.value});

  final String label;
  final int value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label),
          Text('$value', style: const TextStyle(fontWeight: FontWeight.w800)),
        ],
      ),
    );
  }
}

class _CampaignsCard extends StatelessWidget {
  const _CampaignsCard({required this.campaigns});

  final List<CharityImpactCampaign> campaigns;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Campaign impact',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 12),
            if (campaigns.isEmpty)
              Text(
                'Create a campaign to start tracking impact.',
                style: TextStyle(color: Colors.blueGrey.shade700),
              )
            else
              for (final campaign in campaigns) ...[
                _CampaignRow(campaign: campaign),
                if (campaign != campaigns.last) const Divider(height: 24),
              ],
          ],
        ),
      ),
    );
  }
}

class _CampaignRow extends StatelessWidget {
  const _CampaignRow({required this.campaign});

  final CharityImpactCampaign campaign;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                campaign.title,
                style: const TextStyle(fontWeight: FontWeight.w800),
              ),
            ),
            Text(campaign.status),
          ],
        ),
        const SizedBox(height: 8),
        LinearProgressIndicator(
          value: (campaign.progressPercentage / 100).clamp(0, 1),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 16,
          runSpacing: 6,
          children: [
            Text('${campaign.progressPercentage.toStringAsFixed(1)}% funded'),
            Text('${campaign.successfulDonations} donations'),
            Text('${campaign.publishedUpdates} updates'),
            Text('${campaign.milestonesCompleted} milestones'),
            Text('Spend ${_money(campaign.reportedSpend)}'),
          ],
        ),
      ],
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Theme.of(context).colorScheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Expanded(child: Text(message)),
            TextButton(
              onPressed: onRetry,
              child: Text(context.l10n.t('try_again')),
            ),
          ],
        ),
      ),
    );
  }
}

String _money(double value) => 'INR ${value.toStringAsFixed(2)}';
