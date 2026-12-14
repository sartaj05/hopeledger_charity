import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminOperationalHealthPage extends ConsumerStatefulWidget {
  const AdminOperationalHealthPage({super.key});

  @override
  ConsumerState<AdminOperationalHealthPage> createState() =>
      _AdminOperationalHealthPageState();
}

class _AdminOperationalHealthPageState
    extends ConsumerState<AdminOperationalHealthPage> {
  OperationalHealthData? _data;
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
          .loadOperationalHealth();
      if (!mounted) return;
      setState(() {
        _data = data;
        _loading = false;
      });
    } on AdminFailure catch (error) {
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
        title: const Text('Operational health'),
        actions: [
          IconButton(
            tooltip: 'Refresh health',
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
                constraints: const BoxConstraints(maxWidth: 1120),
                child: _loading && data == null
                    ? const Padding(
                        padding: EdgeInsets.symmetric(vertical: 96),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Live platform health for internal operators.',
                            style: Theme.of(context).textTheme.headlineSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Probes are read-only. Escalation cards are derived from configured thresholds and do not mutate operational data.',
                            style: TextStyle(
                              color: Colors.blueGrey.shade700,
                              height: 1.45,
                            ),
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 16),
                            _HealthMessage(message: _error!, isError: true),
                          ],
                          if (data != null) ...[
                            const SizedBox(height: 20),
                            _OverallCard(data: data),
                            const SizedBox(height: 16),
                            if (data.alerts.isNotEmpty) ...[
                              _AlertSection(alerts: data.alerts),
                              const SizedBox(height: 16),
                            ],
                            _MetricSection(data: data),
                            const SizedBox(height: 16),
                            _CheckSection(checks: data.checks),
                            if (data.checkedAt != null) ...[
                              const SizedBox(height: 12),
                              Text(
                                'Last checked ${_formatTime(data.checkedAt!)}',
                                textAlign: TextAlign.right,
                                style: Theme.of(context).textTheme.bodySmall
                                    ?.copyWith(color: Colors.blueGrey.shade600),
                              ),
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

class _OverallCard extends StatelessWidget {
  const _OverallCard({required this.data});

  final OperationalHealthData data;

  @override
  Widget build(BuildContext context) {
    final isHealthy = data.overall == 'HEALTHY';
    final isCritical = data.overall == 'CRITICAL';
    final color = isCritical
        ? Colors.red.shade700
        : isHealthy
        ? Colors.teal.shade700
        : Colors.amber.shade800;
    final icon = isCritical
        ? Icons.error_outline
        : isHealthy
        ? Icons.check_circle_outline
        : Icons.warning_amber_outlined;
    return Card(
      color: color.withValues(alpha: 0.08),
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Row(
          children: [
            Icon(icon, size: 38, color: color),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    data.overall,
                    style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                      color: color,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                  Text(
                    '${data.checks.where((item) => item.isPass).length}/${data.checks.length} service checks passing · ${data.alerts.length} escalation alert(s)',
                    style: TextStyle(color: Colors.blueGrey.shade700),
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

class _MetricSection extends StatelessWidget {
  const _MetricSection({required this.data});

  final OperationalHealthData data;

  @override
  Widget build(BuildContext context) {
    final metrics = [
      ('Pending approvals', 'pending_approvals', Icons.pending_actions),
      (
        'Failed donations (24h)',
        'failed_donations_24h',
        Icons.payments_outlined,
      ),
      (
        'Queued push deliveries',
        'queued_push_deliveries',
        Icons.notifications_none,
      ),
      (
        'Failed push deliveries',
        'failed_push_deliveries',
        Icons.notifications_off_outlined,
      ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Operational queue metrics',
          style: Theme.of(
            context,
          ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final item in metrics)
              SizedBox(
                width: 250,
                child: Card(
                  margin: EdgeInsets.zero,
                  child: ListTile(
                    leading: Icon(item.$3),
                    title: Text('${data.metric(item.$2)}'),
                    subtitle: Text(item.$1),
                    trailing: data.thresholds.containsKey(item.$2)
                        ? Text('≥ ${data.thresholds[item.$2]}')
                        : null,
                  ),
                ),
              ),
          ],
        ),
      ],
    );
  }
}

class _CheckSection extends StatelessWidget {
  const _CheckSection({required this.checks});

  final List<OperationalHealthCheck> checks;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Service checks',
          style: Theme.of(
            context,
          ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 10),
        ...checks.map((check) => _CheckTile(check: check)),
      ],
    );
  }
}

class _CheckTile extends StatelessWidget {
  const _CheckTile({required this.check});

  final OperationalHealthCheck check;

  @override
  Widget build(BuildContext context) {
    final color = check.isFail
        ? Colors.red.shade700
        : check.isPass
        ? Colors.teal.shade700
        : Colors.amber.shade800;
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: Icon(
          check.isFail
              ? Icons.cancel_outlined
              : check.isPass
              ? Icons.check_circle_outline
              : Icons.warning_amber_outlined,
          color: color,
        ),
        title: Text(check.label),
        subtitle: Text(check.detail),
        trailing: Text(
          check.status,
          style: TextStyle(color: color, fontWeight: FontWeight.w800),
        ),
      ),
    );
  }
}

class _AlertSection extends StatelessWidget {
  const _AlertSection({required this.alerts});

  final List<OperationalAlert> alerts;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Colors.red.shade50,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Escalation alerts',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                color: Colors.red.shade900,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 8),
            for (final alert in alerts)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  '${alert.severity}: ${alert.title} (${alert.value} / ${alert.threshold})',
                  style: TextStyle(color: Colors.red.shade800),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _HealthMessage extends StatelessWidget {
  const _HealthMessage({required this.message, required this.isError});

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: isError ? Colors.red.shade50 : null,
      child: Padding(padding: const EdgeInsets.all(14), child: Text(message)),
    );
  }
}

String _formatTime(DateTime value) {
  final local = value.toLocal();
  return '${local.year}-${local.month.toString().padLeft(2, '0')}-${local.day.toString().padLeft(2, '0')} ${local.hour.toString().padLeft(2, '0')}:${local.minute.toString().padLeft(2, '0')}';
}
