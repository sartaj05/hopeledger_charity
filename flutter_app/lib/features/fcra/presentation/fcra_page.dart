import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/auth_controller.dart';
import '../data/fcra_repository.dart';

class FCRAPage extends ConsumerStatefulWidget {
  const FCRAPage({super.key});

  @override
  ConsumerState<FCRAPage> createState() => _FCRAPageState();
}

class _FCRAPageState extends ConsumerState<FCRAPage> {
  AsyncValue<List<FCRARecord>> _records = const AsyncLoading();

  bool get _canReview {
    final role = ref.read(authControllerProvider).user?.role;
    return role == 'CHARITY' || role == 'SUPERADMIN' || role == 'VERIFICATION_OFFICER';
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _records = const AsyncLoading());
    try {
      final records = await ref.read(fcraRepositoryProvider).loadRecords();
      if (mounted) setState(() => _records = AsyncData(records));
    } on FCRAFailure catch (error) {
      if (mounted) setState(() => _records = AsyncError(error, StackTrace.current));
    }
  }

  Future<void> _review(FCRARecord record, bool approve) async {
    try {
      await ref.read(fcraRepositoryProvider).review(
            verificationId: record.id,
            approve: approve,
          );
      await _load();
    } on FCRAFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(_canReview ? 'FCRA donor reviews' : 'FCRA donation status'),
        actions: [IconButton(onPressed: _load, icon: const Icon(Icons.refresh))],
      ),
      body: _records.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('$error')),
        data: (records) => records.isEmpty
            ? const Center(child: Text('No foreign-source donation records.'))
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView.separated(
                  padding: const EdgeInsets.all(20),
                  itemCount: records.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 12),
                  itemBuilder: (context, index) => _RecordCard(
                    record: records[index],
                    canReview: _canReview,
                    onReview: (approve) => _review(records[index], approve),
                  ),
                ),
              ),
      ),
    );
  }
}

class _RecordCard extends StatelessWidget {
  const _RecordCard({
    required this.record,
    required this.canReview,
    required this.onReview,
  });

  final FCRARecord record;
  final bool canReview;
  final ValueChanged<bool> onReview;

  @override
  Widget build(BuildContext context) {
    final statusColor = record.status == 'APPROVED'
        ? Colors.green
        : record.status == 'REJECTED'
            ? Colors.red
            : Colors.orange;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.public_outlined),
                const SizedBox(width: 10),
                Expanded(child: Text(record.transactionId, style: const TextStyle(fontWeight: FontWeight.w800))),
                Chip(label: Text(record.status), backgroundColor: statusColor.withValues(alpha: .14)),
              ],
            ),
            const SizedBox(height: 8),
            Text('${record.charityName} · ${record.sourceCountryCode}'),
            const SizedBox(height: 12),
            Text(record.declaration, style: TextStyle(color: Colors.blueGrey.shade700, height: 1.4)),
            if (record.reviewNote.isNotEmpty) ...[
              const SizedBox(height: 10),
              Text('Review note: ${record.reviewNote}'),
            ],
            if (canReview && record.isPending) ...[
              const SizedBox(height: 14),
              Wrap(
                spacing: 10,
                children: [
                  FilledButton.icon(
                    onPressed: () => onReview(true),
                    icon: const Icon(Icons.check),
                    label: const Text('Approve'),
                  ),
                  OutlinedButton.icon(
                    onPressed: () => onReview(false),
                    icon: const Icon(Icons.close),
                    label: const Text('Reject'),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}
