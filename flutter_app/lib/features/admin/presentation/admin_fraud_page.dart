import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminFraudPage extends ConsumerStatefulWidget {
  const AdminFraudPage({super.key});

  @override
  ConsumerState<AdminFraudPage> createState() => _AdminFraudPageState();
}

class _AdminFraudPageState extends ConsumerState<AdminFraudPage> {
  final _searchController = TextEditingController();
  List<FraudAlertRecord> _alerts = const [];
  FraudSummary? _summary;
  String _status = 'OPEN';
  String _severity = '';
  String _alertType = '';
  String? _error;
  String? _success;
  String? _actionKey;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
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
          .loadFraudAlerts(
            search: _searchController.text,
            status: _status,
            severity: _severity,
            alertType: _alertType,
          );
      if (!mounted) return;
      setState(() {
        _alerts = data.alerts;
        _summary = data.summary;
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

  Future<void> _runScan() async {
    setState(() {
      _actionKey = 'scan';
      _error = null;
      _success = null;
    });
    try {
      final count = await ref.read(adminRepositoryProvider).runFraudScan();
      if (!mounted) return;
      setState(
        () => _success = 'Fraud scan completed. $count new alert(s) created.',
      );
      await _load();
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _actionKey = null);
    }
  }

  Future<void> _markReviewed(FraudAlertRecord alert) async {
    await _runAction(
      'review-${alert.id}',
      () => ref.read(adminRepositoryProvider).markFraudReviewed(alert.id),
      'Alert marked as reviewed.',
    );
  }

  Future<void> _resolve(FraudAlertRecord alert) async {
    final resolution = await _askResolution();
    if (resolution == null || !mounted) return;
    await _runAction(
      'resolve-${alert.id}',
      () => ref
          .read(adminRepositoryProvider)
          .resolveFraud(
            alert.id,
            resolutionNote: resolution.note,
            falsePositive: resolution.falsePositive,
          ),
      resolution.falsePositive
          ? 'Alert marked as a false positive.'
          : 'Alert resolved successfully.',
    );
  }

  Future<void> _addCaseNote(FraudAlertRecord alert) async {
    final controller = TextEditingController();
    final note = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Add case note'),
        content: TextField(
          controller: controller,
          autofocus: true,
          minLines: 3,
          maxLines: 6,
          decoration: const InputDecoration(
            labelText: 'Internal reviewer note',
            hintText: 'Capture evidence, checks, or next steps.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text.trim()),
            child: const Text('Save note'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (note == null || note.isEmpty || !mounted) return;
    await _runAction('note-${alert.id}', () async {
      await ref
          .read(adminRepositoryProvider)
          .addFraudCaseNote(alert.id, note: note);
    }, 'Case note added.');
  }

  Future<void> _reviewAppeal(FraudAppealRecord appeal) async {
    final decision = await _askAppealDecision(appeal);
    if (decision == null || !mounted) return;
    await _runAction('appeal-${appeal.id}', () async {
      await ref
          .read(adminRepositoryProvider)
          .reviewFraudAppeal(
            appeal.id,
            status: decision.status,
            response: decision.response,
          );
    }, 'Appeal decision saved.');
  }

  Future<_AppealDecision?> _askAppealDecision(FraudAppealRecord appeal) async {
    final controller = TextEditingController(text: appeal.response);
    var status = appeal.status == 'UNDER_REVIEW' ? 'UPHELD' : 'DISMISSED';
    final result = await showDialog<_AppealDecision>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Review appeal'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(appeal.reason),
              const SizedBox(height: 14),
              DropdownButtonFormField<String>(
                initialValue: status,
                decoration: const InputDecoration(labelText: 'Decision'),
                items: const [
                  DropdownMenuItem(
                    value: 'UNDER_REVIEW',
                    child: Text('Under review'),
                  ),
                  DropdownMenuItem(value: 'UPHELD', child: Text('Upheld')),
                  DropdownMenuItem(
                    value: 'DISMISSED',
                    child: Text('Dismissed'),
                  ),
                ],
                onChanged: (value) {
                  if (value != null) setDialogState(() => status = value);
                },
              ),
              TextField(
                controller: controller,
                minLines: 2,
                maxLines: 5,
                decoration: const InputDecoration(
                  labelText: 'Reviewer response',
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(
                context,
                _AppealDecision(status, controller.text.trim()),
              ),
              child: const Text('Save decision'),
            ),
          ],
        ),
      ),
    );
    controller.dispose();
    return result;
  }

  Future<void> _runAction(
    String key,
    Future<void> Function() action,
    String success,
  ) async {
    setState(() {
      _actionKey = key;
      _error = null;
      _success = null;
    });
    try {
      await action();
      if (!mounted) return;
      setState(() => _success = success);
      await _load();
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _actionKey = null);
    }
  }

  Future<_Resolution?> _askResolution() async {
    final controller = TextEditingController();
    var falsePositive = false;
    final result = await showDialog<_Resolution>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Resolve fraud alert'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: controller,
                minLines: 3,
                maxLines: 6,
                decoration: const InputDecoration(
                  labelText: 'Resolution note',
                  hintText: 'Record why this alert is being closed.',
                ),
              ),
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: falsePositive,
                onChanged: (value) =>
                    setDialogState(() => falsePositive = value ?? false),
                title: const Text('Mark as false positive'),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(
                context,
                _Resolution(controller.text.trim(), falsePositive),
              ),
              child: const Text('Resolve'),
            ),
          ],
        ),
      ),
    );
    controller.dispose();
    return result;
  }

  Future<void> _openDetail(FraudAlertRecord alert) async {
    try {
      final detail = await ref
          .read(adminRepositoryProvider)
          .loadFraudAlert(alert.id);
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (context) => _FraudDetailDialog(
          alert: detail,
          actionKey: _actionKey,
          onReview: detail.canReview ? () => _markReviewed(detail) : null,
          onResolve: detail.canResolve ? () => _resolve(detail) : null,
          onAddNote: () => _addCaseNote(detail),
          onReviewAppeal: _reviewAppeal,
        ),
      );
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final summary = _summary;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Fraud monitoring'),
        actions: [
          IconButton(
            tooltip: 'Refresh alerts',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
          IconButton(
            tooltip: 'Donor risk profiles',
            onPressed: () => context.push('/superadmin/fraud-risk-profiles'),
            icon: const Icon(Icons.shield_outlined),
          ),
          IconButton(
            tooltip: 'Fraud rule settings',
            onPressed: () => context.push('/superadmin/fraud-rules'),
            icon: const Icon(Icons.tune_outlined),
          ),
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: FilledButton.icon(
              onPressed: _actionKey == 'scan' ? null : _runScan,
              icon: _actionKey == 'scan'
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.radar_outlined),
              label: const Text('Run scan'),
            ),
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
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Review suspicious donation activity.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Use the rule-based fraud scan, then record a review or resolution decision for every alert.',
                      style: TextStyle(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      _MessageBanner(message: _error!, isError: true),
                    ],
                    if (_success != null) ...[
                      const SizedBox(height: 16),
                      _MessageBanner(message: _success!, isError: false),
                    ],
                    if (summary != null) ...[
                      const SizedBox(height: 18),
                      _FraudSummaryRow(summary: summary),
                    ],
                    const SizedBox(height: 18),
                    _FilterCard(
                      searchController: _searchController,
                      status: _status,
                      severity: _severity,
                      alertType: _alertType,
                      onStatusChanged: (value) {
                        setState(() => _status = value ?? '');
                        _load();
                      },
                      onSeverityChanged: (value) {
                        setState(() => _severity = value ?? '');
                        _load();
                      },
                      onAlertTypeChanged: (value) {
                        setState(() => _alertType = value ?? '');
                        _load();
                      },
                      onSearch: _load,
                    ),
                    const SizedBox(height: 18),
                    if (_loading && _alerts.isEmpty)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 72),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (_alerts.isEmpty)
                      const Card(
                        child: Padding(
                          padding: EdgeInsets.all(32),
                          child: Center(
                            child: Text('No fraud alerts match these filters.'),
                          ),
                        ),
                      )
                    else
                      for (final alert in _alerts)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: _FraudCard(
                            alert: alert,
                            actionKey: _actionKey,
                            onTap: () => _openDetail(alert),
                            onReview: alert.canReview
                                ? () => _markReviewed(alert)
                                : null,
                            onResolve: alert.canResolve
                                ? () => _resolve(alert)
                                : null,
                          ),
                        ),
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

class _Resolution {
  const _Resolution(this.note, this.falsePositive);

  final String note;
  final bool falsePositive;
}

class _AppealDecision {
  const _AppealDecision(this.status, this.response);

  final String status;
  final String response;
}

class _FraudSummaryRow extends StatelessWidget {
  const _FraudSummaryRow({required this.summary});

  final FraudSummary summary;

  @override
  Widget build(BuildContext context) {
    final items = [
      ('Open', summary.openAlerts, Icons.shield_outlined, Colors.red),
      (
        'High risk',
        summary.highAlerts,
        Icons.warning_amber_outlined,
        Colors.orange,
      ),
      (
        'Reviewed',
        summary.reviewedAlerts,
        Icons.visibility_outlined,
        Colors.blue,
      ),
      (
        'Resolved',
        summary.resolvedAlerts,
        Icons.check_circle_outline,
        Colors.green,
      ),
      (
        'Risk profiles',
        summary.highRiskProfiles,
        Icons.shield_outlined,
        Colors.deepOrange,
      ),
      (
        'Settlement holds',
        summary.activeSettlementHolds,
        Icons.pause_circle_outline,
        Colors.purple,
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 760 ? 4 : 2;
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
                  child: ListTile(
                    leading: Icon(item.$3, color: item.$4),
                    title: Text(item.$1),
                    subtitle: Text('${item.$2}'),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _FilterCard extends StatelessWidget {
  const _FilterCard({
    required this.searchController,
    required this.status,
    required this.severity,
    required this.alertType,
    required this.onStatusChanged,
    required this.onSeverityChanged,
    required this.onAlertTypeChanged,
    required this.onSearch,
  });

  final TextEditingController searchController;
  final String status;
  final String severity;
  final String alertType;
  final ValueChanged<String?> onStatusChanged;
  final ValueChanged<String?> onSeverityChanged;
  final ValueChanged<String?> onAlertTypeChanged;
  final VoidCallback onSearch;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Wrap(
          spacing: 10,
          runSpacing: 10,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            SizedBox(
              width: 280,
              child: TextField(
                controller: searchController,
                onSubmitted: (_) => onSearch(),
                decoration: const InputDecoration(
                  labelText: 'Search alerts',
                  prefixIcon: Icon(Icons.search),
                ),
              ),
            ),
            _FilterDropdown(
              value: status,
              label: 'Status',
              items: const {
                '': 'All status',
                'OPEN': 'Open',
                'REVIEWED': 'Reviewed',
                'RESOLVED': 'Resolved',
                'FALSE_POSITIVE': 'False positive',
              },
              onChanged: onStatusChanged,
            ),
            _FilterDropdown(
              value: severity,
              label: 'Severity',
              items: const {
                '': 'All severity',
                'LOW': 'Low',
                'MEDIUM': 'Medium',
                'HIGH': 'High',
                'CRITICAL': 'Critical',
              },
              onChanged: onSeverityChanged,
            ),
            _FilterDropdown(
              value: alertType,
              label: 'Alert type',
              items: const {
                '': 'All types',
                'LARGE_DONATION': 'Large donation',
                'FREQUENT_DONATIONS': 'Frequent donations',
                'REPEATED_RECEIVER': 'Repeated receiver',
                'ANONYMOUS_HIGH_VALUE': 'Anonymous high value',
                'BLOCKED_USER_ACTIVITY': 'Blocked user activity',
                'DUPLICATE_DONATION': 'Duplicate donation',
                'UNUSUAL_REFUND': 'Unusual refund',
                'FOREIGN_SOURCE_ANOMALY': 'Foreign source anomaly',
                'UNVERIFIED_ACCOUNT_ACTIVITY': 'Unverified account activity',
              },
              onChanged: onAlertTypeChanged,
            ),
            FilledButton.icon(
              onPressed: onSearch,
              icon: const Icon(Icons.search),
              label: const Text('Search'),
            ),
          ],
        ),
      ),
    );
  }
}

class _FilterDropdown extends StatelessWidget {
  const _FilterDropdown({
    required this.value,
    required this.label,
    required this.items,
    required this.onChanged,
  });

  final String value;
  final String label;
  final Map<String, String> items;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 170,
      child: DropdownButtonFormField<String>(
        initialValue: value,
        decoration: InputDecoration(labelText: label),
        items: [
          for (final item in items.entries)
            DropdownMenuItem(
              value: item.key,
              child: Text(item.value, overflow: TextOverflow.ellipsis),
            ),
        ],
        onChanged: onChanged,
      ),
    );
  }
}

class _FraudCard extends StatelessWidget {
  const _FraudCard({
    required this.alert,
    required this.actionKey,
    required this.onTap,
    required this.onReview,
    required this.onResolve,
  });

  final FraudAlertRecord alert;
  final String? actionKey;
  final VoidCallback onTap;
  final VoidCallback? onReview;
  final VoidCallback? onResolve;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    Icons.warning_amber_outlined,
                    color: _severityColor(alert.severity),
                    size: 28,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          alert.title,
                          style: Theme.of(context).textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          alert.description,
                          maxLines: 3,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                    ),
                  ),
                  _Pill(text: alert.status, color: _statusColor(alert.status)),
                ],
              ),
              const SizedBox(height: 14),
              Wrap(
                spacing: 14,
                runSpacing: 6,
                children: [
                  Text(
                    'Risk ${alert.riskScore}/100 · ${alert.riskBand}',
                    style: const TextStyle(fontWeight: FontWeight.w800),
                  ),
                  Text(
                    alert.severity,
                    style: TextStyle(
                      color: _severityColor(alert.severity),
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  if (alert.userEmail != null) Text(alert.userEmail!),
                  if (alert.transactionId != null)
                    Text('Txn ${alert.transactionId}'),
                ],
              ),
              if (onReview != null || onResolve != null) ...[
                const SizedBox(height: 12),
                Wrap(
                  alignment: WrapAlignment.end,
                  spacing: 8,
                  children: [
                    if (onReview != null)
                      OutlinedButton(
                        onPressed: actionKey?.startsWith('review-') == true
                            ? null
                            : onReview,
                        child: const Text('Mark reviewed'),
                      ),
                    if (onResolve != null)
                      FilledButton(
                        onPressed: actionKey?.startsWith('resolve-') == true
                            ? null
                            : onResolve,
                        child: const Text('Resolve'),
                      ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _FraudDetailDialog extends StatelessWidget {
  const _FraudDetailDialog({
    required this.alert,
    required this.actionKey,
    this.onReview,
    this.onResolve,
    this.onAddNote,
    this.onReviewAppeal,
  });

  final FraudAlertRecord alert;
  final String? actionKey;
  final VoidCallback? onReview;
  final VoidCallback? onResolve;
  final VoidCallback? onAddNote;
  final ValueChanged<FraudAppealRecord>? onReviewAppeal;

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(alert.title),
      content: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            _DetailLine(label: 'Type', value: alert.alertType),
            _DetailLine(label: 'Status', value: alert.status),
            _DetailLine(label: 'Severity', value: alert.severity),
            _DetailLine(label: 'Risk score', value: '${alert.riskScore}/100'),
            _DetailLine(label: 'Risk band', value: alert.riskBand),
            _DetailLine(
              label: 'User',
              value: alert.userEmail ?? alert.username ?? 'Unknown',
            ),
            _DetailLine(
              label: 'Transaction',
              value: alert.transactionId ?? 'Not linked',
            ),
            const SizedBox(height: 8),
            Text(alert.description),
            if (alert.resolutionNote != null) ...[
              const SizedBox(height: 12),
              Text(
                'Resolution note',
                style: Theme.of(context).textTheme.labelLarge,
              ),
              Text(alert.resolutionNote!),
            ],
            const SizedBox(height: 16),
            Text('Case notes', style: Theme.of(context).textTheme.titleSmall),
            if (alert.caseNotes.isEmpty)
              const Text('No reviewer notes yet.')
            else
              for (final note in alert.caseNotes)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                  title: Text(note.note),
                  subtitle: Text(note.authorEmail ?? 'Reviewer'),
                ),
            const SizedBox(height: 12),
            Text('Appeals', style: Theme.of(context).textTheme.titleSmall),
            if (alert.appeals.isEmpty)
              const Text('No appeals submitted.')
            else
              for (final appeal in alert.appeals)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                  title: Text('${appeal.status}: ${appeal.reason}'),
                  subtitle: Text(
                    appeal.response.isEmpty
                        ? 'No response yet.'
                        : appeal.response,
                  ),
                  trailing: appeal.canReview && onReviewAppeal != null
                      ? TextButton(
                          onPressed: () => onReviewAppeal!(appeal),
                          child: const Text('Review'),
                        )
                      : null,
                ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close'),
        ),
        if (onReview != null)
          OutlinedButton(
            onPressed: actionKey != null ? null : onReview,
            child: const Text('Mark reviewed'),
          ),
        if (onResolve != null)
          FilledButton(
            onPressed: actionKey != null ? null : onResolve,
            child: const Text('Resolve'),
          ),
        if (onAddNote != null)
          OutlinedButton.icon(
            onPressed: actionKey != null ? null : onAddNote,
            icon: const Icon(Icons.note_add_outlined),
            label: const Text('Add note'),
          ),
      ],
    );
  }
}

class _DetailLine extends StatelessWidget {
  const _DetailLine({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: '$label: ',
              style: const TextStyle(fontWeight: FontWeight.w800),
            ),
            TextSpan(text: value),
          ],
        ),
      ),
    );
  }
}

class _Pill extends StatelessWidget {
  const _Pill({required this.text, required this.color});

  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .12),
        borderRadius: BorderRadius.circular(99),
      ),
      child: Text(
        text,
        style: TextStyle(color: color, fontWeight: FontWeight.w800),
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message, required this.isError});

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final color = isError
        ? Theme.of(context).colorScheme.error
        : Colors.green.shade700;
    return Card(
      color: isError
          ? Theme.of(context).colorScheme.errorContainer
          : Colors.green.shade50,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Icon(
              isError ? Icons.error_outline : Icons.check_circle_outline,
              color: color,
            ),
            const SizedBox(width: 10),
            Expanded(child: Text(message)),
          ],
        ),
      ),
    );
  }
}

Color _severityColor(String value) {
  switch (value) {
    case 'CRITICAL':
      return Colors.red.shade900;
    case 'HIGH':
      return Colors.red.shade700;
    case 'MEDIUM':
      return Colors.orange.shade800;
    default:
      return Colors.blue.shade700;
  }
}

Color _statusColor(String value) {
  switch (value) {
    case 'RESOLVED':
      return Colors.green.shade700;
    case 'FALSE_POSITIVE':
      return Colors.blueGrey.shade700;
    case 'REVIEWED':
      return Colors.blue.shade700;
    default:
      return Colors.red.shade700;
  }
}
