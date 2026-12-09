import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/app_localizations.dart';
import '../../../core/theme/app_theme.dart';
import '../data/impact_models.dart';
import '../data/impact_repository.dart';

class ImpactReportPage extends ConsumerStatefulWidget {
  const ImpactReportPage({super.key});

  @override
  ConsumerState<ImpactReportPage> createState() => _ImpactReportPageState();
}

class _ImpactReportPageState extends ConsumerState<ImpactReportPage> {
  ImpactReport? _report;
  String? _error;
  int _periodDays = 365;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadReport);
  }

  Future<void> _loadReport() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final report = await ref
          .read(impactRepositoryProvider)
          .loadReport(periodDays: _periodDays);
      if (!mounted) return;
      setState(() {
        _report = report;
        _loading = false;
      });
    } on ImpactFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _changePeriod(int? value) async {
    if (value == null || value == _periodDays) return;
    setState(() => _periodDays = value);
    await _loadReport();
  }

  @override
  Widget build(BuildContext context) {
    final report = _report;
    final l10n = context.l10n;
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('impact_report')),
        actions: [
          IconButton(
            tooltip: l10n.t('refresh_impact_report'),
            onPressed: _loading ? null : _loadReport,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadReport,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 960),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _ReportIntro(
                      periodDays: _periodDays,
                      onPeriodChanged: _changePeriod,
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 14),
                      _MessageBanner(message: _error!),
                    ],
                    const SizedBox(height: 18),
                    if (_loading && report == null)
                      const Padding(
                        padding: EdgeInsets.all(44),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (report == null)
                      const _EmptyReport()
                    else ...[
                      _OverviewGrid(overview: report.overview),
                      const SizedBox(height: 18),
                      _BreakdownCard(
                        title: l10n.t('where_donations_went'),
                        items: report.donationTypeBreakdown,
                        emptyLabel: l10n.t('no_successful_donations'),
                      ),
                      if (report.categoryBreakdown.isNotEmpty) ...[
                        const SizedBox(height: 18),
                        _BreakdownCard(
                          title: l10n.t('help_request_causes'),
                          items: report.categoryBreakdown,
                          emptyLabel: l10n.t('no_help_request_donations'),
                        ),
                      ],
                      if (report.monthlyTrend.isNotEmpty) ...[
                        const SizedBox(height: 18),
                        _TrendCard(points: report.monthlyTrend),
                      ],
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

class _ReportIntro extends StatelessWidget {
  const _ReportIntro({required this.periodDays, required this.onPeriodChanged});

  final int periodDays;
  final ValueChanged<int?> onPeriodChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = context.l10n;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          l10n.t('giving_measured'),
          style: Theme.of(
            context,
          ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 8),
        Text(
          l10n.t('impact_description'),
          style: Theme.of(context).textTheme.bodyLarge?.copyWith(
            color: Colors.blueGrey.shade700,
            height: 1.45,
          ),
        ),
        const SizedBox(height: 18),
        DropdownButtonFormField<int>(
          initialValue: periodDays,
          decoration: InputDecoration(labelText: l10n.t('reporting_period')),
          items: [
            DropdownMenuItem(value: 30, child: Text(l10n.t('last_30_days'))),
            DropdownMenuItem(value: 90, child: Text(l10n.t('last_90_days'))),
            DropdownMenuItem(value: 365, child: Text(l10n.t('last_12_months'))),
          ],
          onChanged: onPeriodChanged,
        ),
      ],
    );
  }
}

class _OverviewGrid extends StatelessWidget {
  const _OverviewGrid({required this.overview});

  final ImpactOverview overview;

  @override
  Widget build(BuildContext context) {
    final items = [
      _MetricItem(
        label: context.l10n.t('total_supported'),
        value: _money(overview.totalAmount),
        icon: Icons.account_balance_wallet_outlined,
      ),
      _MetricItem(
        label: context.l10n.t('successful_donations'),
        value: '${overview.successfulDonations}',
        icon: Icons.volunteer_activism_outlined,
      ),
      _MetricItem(
        label: context.l10n.t('people_supported'),
        value: '${overview.helpRequestsSupported}',
        icon: Icons.people_alt_outlined,
      ),
      _MetricItem(
        label: context.l10n.t('charities_reached'),
        value: '${overview.charitiesSupported}',
        icon: Icons.verified_outlined,
      ),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 720 ? 4 : 2;
        final spacing = 12 * (columns - 1);
        final width = (constraints.maxWidth - spacing) / columns;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final item in items)
              SizedBox(
                width: width,
                child: _MetricCard(item: item),
              ),
          ],
        );
      },
    );
  }
}

class _MetricItem {
  const _MetricItem({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;
}

class _MetricCard extends StatelessWidget {
  const _MetricCard({required this.item});

  final _MetricItem item;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: item.label,
      value: item.value,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(item.icon, color: AppTheme.primary),
              const SizedBox(height: 12),
              Text(item.label, style: Theme.of(context).textTheme.bodySmall),
              const SizedBox(height: 4),
              Text(
                item.value,
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _BreakdownCard extends StatelessWidget {
  const _BreakdownCard({
    required this.title,
    required this.items,
    required this.emptyLabel,
  });

  final String title;
  final List<ImpactBreakdownItem> items;
  final String emptyLabel;

  @override
  Widget build(BuildContext context) {
    final maximum = items.fold<double>(
      0,
      (current, item) => item.amount > current ? item.amount : current,
    );
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 14),
            if (items.isEmpty)
              Text(emptyLabel)
            else
              for (final item in items) ...[
                Row(
                  children: [
                    Expanded(child: Text(item.label)),
                    Text(
                      _money(item.amount),
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Semantics(
                  label: context.l10n.format('funding_progress', {
                    'label': item.label,
                  }),
                  value: _money(item.amount),
                  child: LinearProgressIndicator(
                    value: maximum <= 0 ? 0 : item.amount / maximum,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  context.l10n.format(
                    item.count == 1
                        ? 'successful_donation_one'
                        : 'successful_donation_many',
                    {'count': item.count},
                  ),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                if (item != items.last) const SizedBox(height: 14),
              ],
          ],
        ),
      ),
    );
  }
}

class _TrendCard extends StatelessWidget {
  const _TrendCard({required this.points});

  final List<ImpactTrendPoint> points;

  @override
  Widget build(BuildContext context) {
    final maximum = points.fold<double>(
      0,
      (current, point) => point.amount > current ? point.amount : current,
    );
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              context.l10n.t('monthly_giving_trend'),
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 14),
            for (final point in points) ...[
              Row(
                children: [
                  SizedBox(width: 74, child: Text(point.label)),
                  Expanded(
                    child: Semantics(
                      label: context.l10n.format('trend_donations', {
                        'label': point.label,
                      }),
                      value: _money(point.amount),
                      child: LinearProgressIndicator(
                        value: maximum <= 0 ? 0 : point.amount / maximum,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Text(_money(point.amount)),
                ],
              ),
              if (point != points.last) const SizedBox(height: 12),
            ],
          ],
        ),
      ),
    );
  }
}

class _EmptyReport extends StatelessWidget {
  const _EmptyReport();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          children: [
            const Icon(Icons.insights_outlined, size: 48),
            const SizedBox(height: 12),
            Text(
              context.l10n.t('no_impact_data'),
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            Text(
              context.l10n.t('impact_empty_description'),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.errorContainer,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        message,
        style: TextStyle(color: Theme.of(context).colorScheme.onErrorContainer),
      ),
    );
  }
}

String _money(double value) => 'INR ${value.toStringAsFixed(2)}';
