import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../data/charity_payout_models.dart';
import '../data/charity_payout_repository.dart';

class CharityPayoutPage extends ConsumerStatefulWidget {
  const CharityPayoutPage({super.key});

  @override
  ConsumerState<CharityPayoutPage> createState() => _CharityPayoutPageState();
}

class _CharityPayoutPageState extends ConsumerState<CharityPayoutPage> {
  CharityPayoutReport? _report;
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
      final report = await ref
          .read(charityPayoutRepositoryProvider)
          .loadReport();
      if (!mounted) return;
      setState(() {
        _report = report;
        _loading = false;
      });
    } on CharityPayoutFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final report = _report;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Payout ledger'),
        actions: [
          IconButton(
            tooltip: 'Refresh payout ledger',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && report == null
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 1080),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const _Intro(),
                          if (_error != null) ...[
                            const SizedBox(height: 14),
                            _ErrorBanner(message: _error!),
                          ],
                          if (report != null) ...[
                            const SizedBox(height: 18),
                            _MerchantCard(profile: report.charity),
                            const SizedBox(height: 18),
                            _Metrics(summary: report.summary),
                            const SizedBox(height: 22),
                            Text(
                              'Settlement records',
                              style: Theme.of(context).textTheme.titleLarge
                                  ?.copyWith(fontWeight: FontWeight.w800),
                            ),
                            const SizedBox(height: 12),
                            if (report.results.isEmpty)
                              const _EmptyLedger()
                            else
                              for (final row in report.results)
                                Padding(
                                  padding: const EdgeInsets.only(bottom: 14),
                                  child: _PayoutRowCard(row: row),
                                ),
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

class _Intro extends StatelessWidget {
  const _Intro();

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Charity settlement',
          style: Theme.of(context).textTheme.labelLarge?.copyWith(
            color: AppTheme.primary,
            fontWeight: FontWeight.w800,
            letterSpacing: 1.5,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          'Payout ledger',
          style: Theme.of(
            context,
          ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 8),
        Text(
          'Trace donor payments through gateway fees, refunds, merchant transfers, and settlement status.',
          style: TextStyle(color: Colors.blueGrey.shade700, height: 1.45),
        ),
      ],
    );
  }
}

class _MerchantCard extends StatelessWidget {
  const _MerchantCard({required this.profile});

  final CharitySettlementProfile profile;

  @override
  Widget build(BuildContext context) {
    final color = profile.isOnboarded
        ? Colors.green.shade700
        : Colors.orange.shade800;
    return Card(
      color: Theme.of(context).colorScheme.primaryContainer,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Wrap(
          spacing: 18,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              profile.name,
              style: const TextStyle(fontWeight: FontWeight.w800),
            ),
            Text('Merchant: ${profile.merchantAccountId ?? 'Not onboarded'}'),
            Text(
              'Status: ${profile.merchantStatus}',
              style: TextStyle(color: color, fontWeight: FontWeight.w800),
            ),
          ],
        ),
      ),
    );
  }
}

class _Metrics extends StatelessWidget {
  const _Metrics({required this.summary});

  final CharitySettlementSummary summary;

  @override
  Widget build(BuildContext context) {
    final items = [
      _Metric(
        label: 'Gross received',
        value: summary.grossAmount,
        icon: Icons.payments_outlined,
      ),
      _Metric(
        label: 'Fees',
        value: summary.fees,
        icon: Icons.receipt_long_outlined,
      ),
      _Metric(
        label: 'Refunds',
        value: summary.refunds,
        icon: Icons.currency_exchange_outlined,
      ),
      _Metric(
        label: 'Settled',
        value: summary.settledAmount,
        icon: Icons.account_balance_wallet_outlined,
      ),
      _Metric(
        label: 'Pending',
        value: summary.pendingAmount,
        icon: Icons.pending_actions_outlined,
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 900
            ? 5
            : constraints.maxWidth >= 560
            ? 2
            : 1;
        final width = (constraints.maxWidth - (columns - 1) * 12) / columns;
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

class _Metric {
  const _Metric({required this.label, required this.value, required this.icon});

  final String label;
  final double value;
  final IconData icon;
}

class _MetricCard extends StatelessWidget {
  const _MetricCard({required this.item});

  final _Metric item;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(item.icon, color: AppTheme.primary),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    item.label,
                    style: TextStyle(color: Colors.blueGrey.shade600),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    _money(item.value),
                    style: const TextStyle(fontWeight: FontWeight.w800),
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

class _PayoutRowCard extends StatelessWidget {
  const _PayoutRowCard({required this.row});

  final CharityPayoutRow row;

  @override
  Widget build(BuildContext context) {
    final color = _statusColor(row.settlementStatus);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        row.transactionId,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                      const SizedBox(height: 4),
                      Text('${row.donationType} · ${row.purpose}'),
                    ],
                  ),
                ),
                _StatusBadge(label: row.settlementStatus, color: color),
              ],
            ),
            const SizedBox(height: 14),
            Wrap(
              spacing: 20,
              runSpacing: 10,
              children: [
                _Value(label: 'Gross', value: _money(row.grossAmount)),
                _Value(label: 'Fees', value: _money(row.totalFees)),
                _Value(label: 'Refund', value: _money(row.refundAmount)),
                _Value(
                  label: 'Transfer',
                  value: row.transferCount == 0
                      ? 'Not recorded'
                      : '${_money(row.transferAmount)} (${row.transferCount})',
                ),
                _Value(label: 'Date', value: _date(row.donationDate)),
              ],
            ),
            if (row.paymentId != null || row.refundId != null) ...[
              const SizedBox(height: 12),
              Text(
                [
                  if (row.paymentId != null) 'Payment ${row.paymentId}',
                  if (row.refundId != null) 'Refund ${row.refundId}',
                ].join(' · '),
                style: TextStyle(color: Colors.blueGrey.shade600, fontSize: 12),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge({required this.label, required this.color});

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: color,
          fontSize: 11,
          fontWeight: FontWeight.w800,
        ),
      ),
    );
  }
}

class _Value extends StatelessWidget {
  const _Value({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(color: Colors.blueGrey.shade600, fontSize: 12),
        ),
        const SizedBox(height: 3),
        Text(value, style: const TextStyle(fontWeight: FontWeight.w700)),
      ],
    );
  }
}

class _EmptyLedger extends StatelessWidget {
  const _EmptyLedger();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(30),
        child: Column(
          children: [
            const Icon(Icons.account_balance_wallet_outlined, size: 48),
            const SizedBox(height: 12),
            Text(
              'No payout records yet',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'Successful charity donations will appear after payment evidence is available.',
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Colors.red.shade50,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Text(message, style: TextStyle(color: Colors.red.shade800)),
      ),
    );
  }
}

Color _statusColor(String status) {
  switch (status) {
    case 'SETTLED':
      return Colors.green.shade700;
    case 'REFUNDED':
      return Colors.deepPurple.shade700;
    case 'BLOCKED_MERCHANT':
      return Colors.red.shade700;
    default:
      return Colors.orange.shade800;
  }
}

String _money(double value) => 'INR ${value.toStringAsFixed(2)}';

String _date(DateTime? value) => value == null
    ? 'Not available'
    : '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
