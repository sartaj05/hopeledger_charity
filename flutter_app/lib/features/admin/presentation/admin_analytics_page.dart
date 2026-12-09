import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminAnalyticsPage extends ConsumerStatefulWidget {
  const AdminAnalyticsPage({super.key});

  @override
  ConsumerState<AdminAnalyticsPage> createState() => _AdminAnalyticsPageState();
}

class _AdminAnalyticsPageState extends ConsumerState<AdminAnalyticsPage> {
  AnalyticsData? _data;
  int _days = 7;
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
      final data = await ref
          .read(adminRepositoryProvider)
          .loadAnalytics(days: _days);
      if (!mounted) return;
      setState(() {
        _data = data;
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
    final data = _data;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Platform analytics'),
        actions: [
          DropdownButton<int>(
            value: _days,
            underline: const SizedBox.shrink(),
            items: const [
              DropdownMenuItem(value: 7, child: Text('7 days')),
              DropdownMenuItem(value: 30, child: Text('30 days')),
              DropdownMenuItem(value: 90, child: Text('90 days')),
            ],
            onChanged: (value) {
              if (value == null) return;
              setState(() => _days = value);
              _load();
            },
          ),
          IconButton(
            tooltip: 'Refresh analytics',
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
                constraints: const BoxConstraints(maxWidth: 1180),
                child: _loading && data == null
                    ? const Padding(
                        padding: EdgeInsets.symmetric(vertical: 96),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Understand platform impact and risk.',
                            style: Theme.of(context).textTheme.headlineSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Donation trends and status breakdowns come directly from the protected analytics endpoint.',
                            style: TextStyle(
                              color: Colors.blueGrey.shade700,
                              height: 1.45,
                            ),
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 16),
                            _ErrorBanner(message: _error!, onRetry: _load),
                          ],
                          if (data != null) ...[
                            const SizedBox(height: 20),
                            _MetricGrid(overview: data.overview),
                            const SizedBox(height: 20),
                            _TrendCard(data: data),
                            const SizedBox(height: 20),
                            _BreakdownGrid(data: data),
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
  const _MetricGrid({required this.overview});

  final AnalyticsOverview overview;

  @override
  Widget build(BuildContext context) {
    final averageDonation = overview.totalDonations == 0
        ? 0
        : overview.totalDonationAmount / overview.totalDonations;
    final funding = overview.campaignGoalAmount == 0
        ? 0
        : (overview.campaignCollectedAmount / overview.campaignGoalAmount * 100)
              .clamp(0, 100);
    final items = [
      (
        'Users',
        '${overview.totalUsers}',
        '${overview.activeUsers} active',
        Icons.people_outline,
      ),
      (
        'Approved charities',
        '${overview.approvedCharities}',
        '${overview.totalCharities} total',
        Icons.business_outlined,
      ),
      (
        'Active campaigns',
        '${overview.activeCampaigns}',
        '${overview.totalCampaigns} total',
        Icons.campaign_outlined,
      ),
      (
        'Donations',
        '₹${overview.totalDonationAmount.toStringAsFixed(0)}',
        '${overview.totalDonations} successful',
        Icons.payments_outlined,
      ),
      (
        'Average donation',
        '₹${averageDonation.toStringAsFixed(0)}',
        'Per successful donation',
        Icons.currency_rupee,
      ),
      (
        'Success rate',
        '${overview.donationSuccessRate.toStringAsFixed(1)}%',
        '${overview.pendingDonations} pending · ${overview.failedDonations} failed',
        Icons.insights_outlined,
      ),
      (
        'Campaign funding',
        '${funding.toStringAsFixed(1)}%',
        'Collected against goals',
        Icons.track_changes_outlined,
      ),
      (
        'Open fraud alerts',
        '${overview.openFraudAlerts}',
        'Needs review',
        Icons.shield_outlined,
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 1000
            ? 4
            : constraints.maxWidth >= 600
            ? 2
            : 1;
        final width = (constraints.maxWidth - ((columns - 1) * 10)) / columns;
        return Wrap(
          spacing: 10,
          runSpacing: 10,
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
                          item.$4,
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
                              const SizedBox(height: 3),
                              Text(
                                item.$2,
                                style: Theme.of(context).textTheme.titleLarge
                                    ?.copyWith(fontWeight: FontWeight.w800),
                              ),
                              Text(
                                item.$3,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(
                                  color: Colors.blueGrey.shade700,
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
          ],
        );
      },
    );
  }
}

class _TrendCard extends StatelessWidget {
  const _TrendCard({required this.data});

  final AnalyticsData data;

  @override
  Widget build(BuildContext context) {
    final maxAmount = data.dailyDonations.fold<double>(
      0,
      (max, item) => item.amount > max ? item.amount : max,
    );
    final total = data.dailyDonations.fold<double>(
      0,
      (sum, item) => sum + item.amount,
    );
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Donation trend · last ${data.periodDays} days',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 4),
            Text(
              'Total in period: ₹${total.toStringAsFixed(0)}',
              style: TextStyle(color: Colors.blueGrey.shade700),
            ),
            const SizedBox(height: 16),
            if (data.dailyDonations.isEmpty)
              const Text('No donation trend data available.')
            else
              for (final point in data.dailyDonations)
                Padding(
                  padding: const EdgeInsets.only(bottom: 9),
                  child: Row(
                    children: [
                      SizedBox(
                        width: 48,
                        child: Text(
                          point.label,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ),
                      Expanded(
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(99),
                          child: LinearProgressIndicator(
                            minHeight: 10,
                            value: maxAmount == 0
                                ? 0
                                : point.amount / maxAmount,
                          ),
                        ),
                      ),
                      const SizedBox(width: 10),
                      SizedBox(
                        width: 84,
                        child: Text(
                          '₹${point.amount.toStringAsFixed(0)}',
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

class _BreakdownGrid extends StatelessWidget {
  const _BreakdownGrid({required this.data});

  final AnalyticsData data;

  @override
  Widget build(BuildContext context) {
    const keys = [
      ('users_by_role', 'Users by role'),
      ('charities_by_status', 'Charity status'),
      ('campaigns_by_status', 'Campaign status'),
      ('help_requests_by_status', 'Help request status'),
      ('donations_by_type', 'Donation types'),
      ('fraud_by_status', 'Fraud status'),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 900 ? 2 : 1;
        final width = (constraints.maxWidth - ((columns - 1) * 12)) / columns;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final item in keys)
              SizedBox(
                width: width,
                child: _BreakdownCard(
                  title: item.$2,
                  values: data.breakdowns[item.$1] ?? const [],
                ),
              ),
          ],
        );
      },
    );
  }
}

class _BreakdownCard extends StatelessWidget {
  const _BreakdownCard({required this.title, required this.values});

  final String title;
  final List<BreakdownItem> values;

  @override
  Widget build(BuildContext context) {
    final maxValue = values.fold<int>(0, (max, item) {
      final value = item.amount?.round() ?? item.count ?? item.value;
      return value > max ? value : max;
    });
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
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 14),
            if (values.isEmpty)
              Text(
                'No data available.',
                style: TextStyle(color: Colors.blueGrey.shade700),
              )
            else
              for (final item in values)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              item.label,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                          Text(
                            _valueLabel(item),
                            style: const TextStyle(fontWeight: FontWeight.w800),
                          ),
                        ],
                      ),
                      const SizedBox(height: 5),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(99),
                        child: LinearProgressIndicator(
                          minHeight: 8,
                          value: maxValue == 0
                              ? 0
                              : (item.amount?.round() ??
                                        item.count ??
                                        item.value) /
                                    maxValue,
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

String _valueLabel(BreakdownItem item) {
  if (item.amount != null) return '₹${item.amount!.toStringAsFixed(0)}';
  return '${item.count ?? item.value}';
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
        padding: const EdgeInsets.all(14),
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
