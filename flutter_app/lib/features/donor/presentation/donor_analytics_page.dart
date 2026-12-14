import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/app_localizations.dart';
import '../data/donor_analytics_models.dart';
import '../data/donor_analytics_repository.dart';

class DonorAnalyticsPage extends ConsumerStatefulWidget {
  const DonorAnalyticsPage({super.key});

  @override
  ConsumerState<DonorAnalyticsPage> createState() => _DonorAnalyticsPageState();
}

class _DonorAnalyticsPageState extends ConsumerState<DonorAnalyticsPage> {
  DonorAnalyticsData? _data;
  String? _error;
  int _periodDays = 365;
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
          .read(donorAnalyticsRepositoryProvider)
          .load(periodDays: _periodDays);
      if (!mounted) return;
      setState(() {
        _data = data;
        _loading = false;
      });
    } on DonorAnalyticsFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  Future<void> _changePeriod(int? value) async {
    if (value == null || value == _periodDays) return;
    setState(() => _periodDays = value);
    await _load();
  }

  @override
  Widget build(BuildContext context) {
    final data = _data;
    final l10n = context.l10n;
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('donor_analytics')),
        actions: [
          IconButton(
            tooltip: l10n.t('refresh_analytics'),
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
                      l10n.t('donor_analytics'),
                      style: Theme.of(context).textTheme.headlineMedium
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      l10n.t('donor_analytics_description'),
                      style: TextStyle(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    const SizedBox(height: 16),
                    DropdownButtonFormField<int>(
                      initialValue: _periodDays,
                      decoration: InputDecoration(
                        labelText: l10n.t('reporting_period'),
                      ),
                      items: [
                        DropdownMenuItem(
                          value: 30,
                          child: Text(l10n.t('last_30_days')),
                        ),
                        DropdownMenuItem(
                          value: 90,
                          child: Text(l10n.t('last_90_days')),
                        ),
                        DropdownMenuItem(
                          value: 365,
                          child: Text(l10n.t('last_12_months')),
                        ),
                      ],
                      onChanged: _changePeriod,
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 14),
                      _MessageBanner(message: _error!, onRetry: _load),
                    ],
                    const SizedBox(height: 18),
                    if (_loading && data == null)
                      const Padding(
                        padding: EdgeInsets.all(44),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (data == null)
                      Text(l10n.t('no_analytics_data'))
                    else ...[
                      _OverviewGrid(data: data),
                      const SizedBox(height: 18),
                      _StreakCard(streak: data.givingStreak),
                      const SizedBox(height: 18),
                      _TrendCard(points: data.monthlyTrend),
                      const SizedBox(height: 18),
                      _BreakdownRow(data: data),
                      const SizedBox(height: 18),
                      _DestinationCard(destinations: data.topDestinations),
                      const SizedBox(height: 18),
                      _ReceiptCard(summary: data.receiptSummary),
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

class _OverviewGrid extends StatelessWidget {
  const _OverviewGrid({required this.data});

  final DonorAnalyticsData data;

  @override
  Widget build(BuildContext context) {
    final overview = data.overview;
    final items = [
      (
        'Successful giving',
        _money(overview.successfulAmount),
        Icons.volunteer_activism_outlined,
      ),
      (
        'Successful donations',
        '${overview.successfulCount}',
        Icons.payments_outlined,
      ),
      (
        'Average donation',
        _money(overview.averageAmount),
        Icons.insights_outlined,
      ),
      (
        'Refunded amount',
        _money(overview.refundedAmount),
        Icons.currency_exchange_outlined,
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

class _TrendCard extends StatelessWidget {
  const _TrendCard({required this.points});

  final List<DonorAnalyticsTrendPoint> points;

  @override
  Widget build(BuildContext context) {
    final maxAmount = points.fold<double>(
      0,
      (max, point) => point.amount > max ? point.amount : max,
    );
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Monthly giving trend',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 14),
            if (points.isEmpty)
              const Text('No successful giving in this period.')
            else
              for (final point in points)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Row(
                    children: [
                      SizedBox(width: 82, child: Text(point.label)),
                      Expanded(
                        child: LinearProgressIndicator(
                          minHeight: 10,
                          value: maxAmount == 0 ? 0 : point.amount / maxAmount,
                        ),
                      ),
                      const SizedBox(width: 10),
                      SizedBox(
                        width: 92,
                        child: Text(
                          _money(point.amount),
                          textAlign: TextAlign.right,
                        ),
                      ),
                    ],
                  ),
                ),
          ],
        ),
      ),
    );
  }
}

class _BreakdownRow extends StatelessWidget {
  const _BreakdownRow({required this.data});

  final DonorAnalyticsData data;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final width = constraints.maxWidth >= 720
            ? (constraints.maxWidth - 12) / 2
            : constraints.maxWidth;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            SizedBox(
              width: width,
              child: _ListCard(
                title: 'Donation mix',
                emptyText: 'No donation mix data.',
                children: [
                  for (final item in data.donationMix)
                    _ListRow(label: item.label, value: _money(item.amount)),
                ],
              ),
            ),
            SizedBox(
              width: width,
              child: _StreakCard(streak: data.givingStreak),
            ),
          ],
        );
      },
    );
  }
}

class _StreakCard extends StatelessWidget {
  const _StreakCard({required this.streak});

  final DonorGivingStreak streak;

  @override
  Widget build(BuildContext context) {
    return _ListCard(
      title: 'Giving consistency',
      emptyText: 'Start giving to build a monthly streak.',
      children: [
        _ListRow(
          label: 'Current streak',
          value: '${streak.currentMonths} months',
        ),
        _ListRow(label: 'Best streak', value: '${streak.bestMonths} months'),
        _ListRow(label: 'Active months', value: '${streak.activeMonths}'),
      ],
    );
  }
}

class _DestinationCard extends StatelessWidget {
  const _DestinationCard({required this.destinations});

  final List<DonorAnalyticsDestination> destinations;

  @override
  Widget build(BuildContext context) {
    return _ListCard(
      title: 'Top destinations',
      emptyText: 'Your supported charities and campaigns will appear here.',
      children: [
        for (final destination in destinations)
          _ListRow(
            label: destination.name,
            value: '${_money(destination.amount)} · ${destination.count} gifts',
          ),
      ],
    );
  }
}

class _ReceiptCard extends StatelessWidget {
  const _ReceiptCard({required this.summary});

  final DonorReceiptSummary summary;

  @override
  Widget build(BuildContext context) {
    return _ListCard(
      title: 'Tax receipt delivery',
      emptyText: 'Eligible tax receipts will appear here.',
      children: [
        _ListRow(label: 'Issued', value: '${summary.issued}'),
        _ListRow(label: 'Delivered', value: '${summary.sent}'),
        _ListRow(label: 'Pending', value: '${summary.pending}'),
        _ListRow(label: 'Failed', value: '${summary.failed}'),
      ],
    );
  }
}

class _ListCard extends StatelessWidget {
  const _ListCard({
    required this.title,
    required this.emptyText,
    required this.children,
  });

  final String title;
  final String emptyText;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            if (children.isEmpty)
              Text(emptyText, style: TextStyle(color: Colors.blueGrey.shade700))
            else
              ...children,
          ],
        ),
      ),
    );
  }
}

class _ListRow extends StatelessWidget {
  const _ListRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Expanded(child: Text(label, overflow: TextOverflow.ellipsis)),
          const SizedBox(width: 10),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message, required this.onRetry});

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
