import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../data/donation_history_repository.dart';
import '../data/refund_models.dart';

class RefundRequestsPage extends ConsumerStatefulWidget {
  const RefundRequestsPage({super.key});

  @override
  ConsumerState<RefundRequestsPage> createState() => _RefundRequestsPageState();
}

class _RefundRequestsPageState extends ConsumerState<RefundRequestsPage> {
  List<RefundRequestSummary> _requests = const [];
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
      final requests = await ref
          .read(donationHistoryRepositoryProvider)
          .loadRefundRequests();
      if (!mounted) return;
      setState(() {
        _requests = requests;
        _loading = false;
      });
    } on DonationHistoryFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Refund & dispute requests'),
        actions: [
          IconButton(
            tooltip: 'Refresh refund requests',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && _requests.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 820),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Refund request status',
                            style: Theme.of(context).textTheme.headlineMedium
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Refunds go through the receiving charity and administrator review. The payment gateway is updated only after the approval workflow completes.',
                            style: TextStyle(
                              color: Colors.blueGrey.shade700,
                              height: 1.45,
                            ),
                          ),
                          const SizedBox(height: 18),
                          if (_error != null) ...[
                            _ErrorBanner(message: _error!),
                            const SizedBox(height: 18),
                          ],
                          if (_requests.isEmpty)
                            const _EmptyRequests()
                          else
                            for (final request in _requests)
                              Padding(
                                padding: const EdgeInsets.only(bottom: 14),
                                child: _RefundCard(request: request),
                              ),
                          const SizedBox(height: 8),
                          OutlinedButton.icon(
                            onPressed: () => context.go('/user/donations'),
                            icon: const Icon(Icons.receipt_long_outlined),
                            label: const Text('Back to donation history'),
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

class _RefundCard extends StatelessWidget {
  const _RefundCard({required this.request});

  final RefundRequestSummary request;

  @override
  Widget build(BuildContext context) {
    final statusColor = _statusColor(request.status);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                CircleAvatar(
                  backgroundColor: statusColor.withValues(alpha: 0.12),
                  child: Icon(Icons.currency_exchange, color: statusColor),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        request.transactionId,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                      const SizedBox(height: 4),
                      Text('Donation #${request.donationId}'),
                    ],
                  ),
                ),
                _StatusBadge(label: request.statusLabel, color: statusColor),
              ],
            ),
            const SizedBox(height: 16),
            Wrap(
              spacing: 18,
              runSpacing: 8,
              children: [
                _Info(label: 'Amount', value: _money(request.amount)),
                _Info(label: 'Submitted', value: _date(request.createdAt)),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              request.reason,
              style: TextStyle(color: Colors.blueGrey.shade700, height: 1.4),
            ),
            if (request.charityReviewNote.isNotEmpty) ...[
              const SizedBox(height: 12),
              _ReviewNote(
                label: 'Charity review',
                note: request.charityReviewNote,
              ),
            ],
            if (request.adminReviewNote.isNotEmpty) ...[
              const SizedBox(height: 12),
              _ReviewNote(
                label: 'Administrator review',
                note: request.adminReviewNote,
              ),
            ],
            if (request.failureMessage.isNotEmpty) ...[
              const SizedBox(height: 12),
              _ReviewNote(
                label: 'Processing note',
                note: request.failureMessage,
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
    return Flexible(
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(999),
        ),
        child: Text(
          label,
          textAlign: TextAlign.center,
          style: TextStyle(
            color: color,
            fontSize: 11,
            fontWeight: FontWeight.w800,
          ),
        ),
      ),
    );
  }
}

class _Info extends StatelessWidget {
  const _Info({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text('$label: ', style: const TextStyle(fontWeight: FontWeight.w700)),
        Text(value),
      ],
    );
  }
}

class _ReviewNote extends StatelessWidget {
  const _ReviewNote({required this.label, required this.note});

  final String label;
  final String note;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.blueGrey.shade50,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text('$label: $note'),
    );
  }
}

class _EmptyRequests extends StatelessWidget {
  const _EmptyRequests();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(30),
        child: Column(
          children: [
            const Icon(Icons.currency_exchange, size: 48),
            const SizedBox(height: 12),
            Text(
              'No refund requests yet',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'Successful donations can start a refund request from donation history.',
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
    case 'COMPLETED':
      return Colors.green.shade700;
    case 'CHARITY_REJECTED':
    case 'ADMIN_REJECTED':
    case 'FAILED':
      return Colors.red.shade700;
    case 'PROCESSING':
      return Colors.blue.shade700;
    default:
      return AppTheme.primary;
  }
}

String _money(double value) => 'INR ${value.toStringAsFixed(2)}';

String _date(DateTime? value) => value == null
    ? 'Not available'
    : '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
