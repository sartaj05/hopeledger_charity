import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/auth_controller.dart';
import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminReviewQueuePage extends ConsumerStatefulWidget {
  const AdminReviewQueuePage({super.key});

  @override
  ConsumerState<AdminReviewQueuePage> createState() =>
      _AdminReviewQueuePageState();
}

class _AdminReviewQueuePageState extends ConsumerState<AdminReviewQueuePage> {
  ReviewQueueData? _queue;
  String _targetType = '';
  String? _error;
  bool _loading = true;
  String? _actionKey;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  Future<void> _load() async {
    if (mounted) setState(() => _loading = true);
    try {
      final queue = await ref
          .read(adminRepositoryProvider)
          .loadReviewQueue(
            targetType: _targetType.isEmpty ? null : _targetType,
          );
      if (!mounted) return;
      setState(() {
        _queue = queue;
        _error = null;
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

  Future<void> _assignToMe(ReviewAssignmentRecord record) async {
    final user = ref.read(authControllerProvider).user;
    if (user == null) return;
    await _runAction(
      'assign-${record.id}',
      () => ref
          .read(adminRepositoryProvider)
          .assignReview(
            targetType: record.targetType,
            targetId: record.targetId,
            assignedToId: user.id,
            priority: record.priority,
            notes: record.notes,
          ),
      'Review assigned to you.',
    );
  }

  Future<void> _complete(ReviewAssignmentRecord record) async {
    await _runAction(
      'complete-${record.id}',
      () => ref
          .read(adminRepositoryProvider)
          .updateReview(record.id, status: 'COMPLETED'),
      'Review marked complete.',
    );
  }

  Future<void> _runAction(
    String key,
    Future<Object?> Function() action,
    String success,
  ) async {
    setState(() {
      _actionKey = key;
      _error = null;
    });
    try {
      await action();
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(success)));
      await _load();
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _actionKey = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final queue = _queue;
    final records = queue?.results ?? const <ReviewAssignmentRecord>[];
    final user = ref.watch(authControllerProvider).user;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Reviewer SLA queue'),
        actions: [
          IconButton(
            tooltip: 'Refresh review queue',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 40),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1000),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Own the next review and keep it inside its SLA.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Pending charities, campaigns, and beneficiary requests appear here with due dates and overdue state.',
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                    const SizedBox(height: 18),
                    if (queue != null)
                      Wrap(
                        spacing: 10,
                        runSpacing: 10,
                        children: [
                          _SummaryChip(
                            label: 'Total',
                            value: queue.summaryValue('total'),
                          ),
                          _SummaryChip(
                            label: 'Queued',
                            value: queue.summaryValue('queued'),
                          ),
                          _SummaryChip(
                            label: 'In progress',
                            value: queue.summaryValue('in_progress'),
                          ),
                          _SummaryChip(
                            label: 'Overdue',
                            value: queue.summaryValue('overdue'),
                            danger: true,
                          ),
                        ],
                      ),
                    const SizedBox(height: 18),
                    Wrap(
                      spacing: 8,
                      children: [
                        _filterChip('All', ''),
                        _filterChip('Charities', 'CHARITY'),
                        _filterChip('Campaigns', 'CAMPAIGN'),
                        _filterChip('Help requests', 'HELP_REQUEST'),
                      ],
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      Text(
                        _error!,
                        style: TextStyle(color: Colors.red.shade700),
                      ),
                    ],
                    const SizedBox(height: 18),
                    if (_loading && queue == null)
                      const Center(child: CircularProgressIndicator())
                    else if (records.isEmpty)
                      const _EmptyQueue()
                    else
                      ...records.map(
                        (record) => _ReviewCard(
                          record: record,
                          isBusy: _actionKey != null,
                          isCurrentUser: record.assignedToEmail == user?.email,
                          onAssign: () => _assignToMe(record),
                          onComplete: () => _complete(record),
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

  Widget _filterChip(String label, String value) {
    return ChoiceChip(
      label: Text(label),
      selected: _targetType == value,
      onSelected: (_) {
        setState(() => _targetType = value);
        _load();
      },
    );
  }
}

class _SummaryChip extends StatelessWidget {
  const _SummaryChip({
    required this.label,
    required this.value,
    this.danger = false,
  });

  final String label;
  final int value;
  final bool danger;

  @override
  Widget build(BuildContext context) {
    return Chip(
      label: Text('$label: $value'),
      backgroundColor: danger ? Colors.red.shade50 : Colors.blueGrey.shade50,
      labelStyle: TextStyle(
        color: danger ? Colors.red.shade800 : Colors.blueGrey.shade800,
        fontWeight: FontWeight.w700,
      ),
    );
  }
}

class _ReviewCard extends StatelessWidget {
  const _ReviewCard({
    required this.record,
    required this.isBusy,
    required this.isCurrentUser,
    required this.onAssign,
    required this.onComplete,
  });

  final ReviewAssignmentRecord record;
  final bool isBusy;
  final bool isCurrentUser;
  final VoidCallback onAssign;
  final VoidCallback onComplete;

  @override
  Widget build(BuildContext context) {
    final color = record.isOverdue ? Colors.red.shade700 : Colors.blue.shade700;
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    record.targetDisplay,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                Chip(label: Text(record.targetTypeLabel)),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              'Due ${_date(record.dueAt)} · ${record.statusLabel}',
              style: TextStyle(color: color, fontWeight: FontWeight.w700),
            ),
            if (record.assignedToEmail != null) ...[
              const SizedBox(height: 6),
              Text('Reviewer: ${record.assignedToEmail}'),
            ],
            if (record.notes.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(
                record.notes,
                style: TextStyle(color: Colors.blueGrey.shade700),
              ),
            ],
            const SizedBox(height: 12),
            Wrap(
              alignment: WrapAlignment.end,
              spacing: 10,
              runSpacing: 8,
              children: [
                if (record.status != 'COMPLETED' && !isCurrentUser)
                  OutlinedButton.icon(
                    onPressed: isBusy ? null : onAssign,
                    icon: const Icon(Icons.person_add_alt_1_outlined),
                    label: const Text('Assign to me'),
                  ),
                if (record.status != 'COMPLETED' && isCurrentUser)
                  FilledButton.icon(
                    onPressed: isBusy ? null : onComplete,
                    icon: const Icon(Icons.check_circle_outline),
                    label: const Text('Complete review'),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _EmptyQueue extends StatelessWidget {
  const _EmptyQueue();

  @override
  Widget build(BuildContext context) {
    return const Card(
      child: Padding(
        padding: EdgeInsets.all(28),
        child: Text(
          'No review assignments match this filter.',
          textAlign: TextAlign.center,
        ),
      ),
    );
  }
}

String _date(DateTime? value) {
  if (value == null) return 'No due date';
  return '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
}
