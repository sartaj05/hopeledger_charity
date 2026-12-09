import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../data/help_request_repository.dart';

class MyHelpRequestsPage extends ConsumerStatefulWidget {
  const MyHelpRequestsPage({super.key});

  @override
  ConsumerState<MyHelpRequestsPage> createState() => _MyHelpRequestsPageState();
}

class _MyHelpRequestsPageState extends ConsumerState<MyHelpRequestsPage> {
  List<HelpRequestSummary> _requests = const [];
  bool _loading = true;
  int? _closingId;
  String? _error;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadRequests);
  }

  Future<void> _loadRequests() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final requests = await ref
          .read(helpRequestRepositoryProvider)
          .loadMyRequests();
      if (!mounted) return;
      setState(() {
        _requests = requests;
        _loading = false;
      });
    } on HelpRequestFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _closeRequest(HelpRequestSummary request) async {
    final shouldClose = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Close help request?'),
        content: const Text(
          'Closing this request stops it from accepting new donations.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Close request'),
          ),
        ],
      ),
    );

    if (shouldClose != true) return;
    setState(() {
      _closingId = request.id;
      _error = null;
    });

    try {
      await ref.read(helpRequestRepositoryProvider).closeRequest(request.id);
      if (!mounted) return;
      setState(() {
        _requests = _requests
            .map(
              (item) => item.id == request.id
                  ? item.copyWith(
                      verificationStatus: 'CLOSED',
                      isPublic: false,
                      canReceiveDonations: false,
                    )
                  : item,
            )
            .toList();
        _closingId = null;
      });
    } on HelpRequestFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _closingId = null;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('My help requests'),
        actions: [
          IconButton(
            tooltip: 'Create help request',
            onPressed: () => context.go('/user/help-requests/create'),
            icon: const Icon(Icons.add_task_outlined),
          ),
        ],
      ),
      body: _loading && _requests.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 960),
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
                                    'My requests',
                                    style: Theme.of(context)
                                        .textTheme
                                        .headlineMedium
                                        ?.copyWith(fontWeight: FontWeight.w800),
                                  ),
                                  const SizedBox(height: 8),
                                  Text(
                                    'Track verification status, funding progress, and supporting documents.',
                                    style: Theme.of(context).textTheme.bodyLarge
                                        ?.copyWith(
                                          color: Colors.blueGrey.shade700,
                                        ),
                                  ),
                                ],
                              ),
                            ),
                            IconButton(
                              tooltip: 'Refresh requests',
                              onPressed: _loading ? null : _loadRequests,
                              icon: const Icon(Icons.refresh),
                            ),
                          ],
                        ),
                        const SizedBox(height: 20),
                        if (_error != null) ...[
                          _ErrorBanner(message: _error!),
                          const SizedBox(height: 20),
                        ],
                        if (_requests.isEmpty)
                          const _EmptyRequests()
                        else
                          LayoutBuilder(
                            builder: (context, constraints) {
                              final columns = constraints.maxWidth >= 760
                                  ? 2
                                  : 1;
                              final width =
                                  (constraints.maxWidth - (columns - 1) * 18) /
                                  columns;
                              return Wrap(
                                spacing: 18,
                                runSpacing: 18,
                                children: [
                                  for (final request in _requests)
                                    SizedBox(
                                      width: width,
                                      child: _RequestCard(
                                        request: request,
                                        closing: _closingId == request.id,
                                        onClose: () => _closeRequest(request),
                                      ),
                                    ),
                                ],
                              );
                            },
                          ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
    );
  }
}

class _RequestCard extends StatelessWidget {
  const _RequestCard({
    required this.request,
    required this.closing,
    required this.onClose,
  });

  final HelpRequestSummary request;
  final bool closing;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final progress = (request.fundingPercentage / 100).clamp(0.0, 1.0);
    final statusColor = _statusColor(request.verificationStatus);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 46,
                  height: 46,
                  decoration: BoxDecoration(
                    color: AppTheme.pageBackground,
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Icon(
                    request.isUrgent
                        ? Icons.priority_high
                        : Icons.assignment_outlined,
                    color: request.isUrgent
                        ? Colors.deepOrange
                        : AppTheme.primary,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    request.title,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                _StatusBadge(
                  status: request.verificationStatus,
                  color: statusColor,
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              [request.city, request.state]
                  .whereType<String>()
                  .where((value) => value.isNotEmpty)
                  .join(', '),
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: Colors.blueGrey.shade600),
            ),
            const SizedBox(height: 18),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                _InfoChip(label: request.category ?? 'General'),
                _InfoChip(label: 'Required ${_money(request.requiredAmount)}'),
                _InfoChip(
                  label:
                      '${request.documents.length} document${request.documents.length == 1 ? '' : 's'}',
                ),
              ],
            ),
            const SizedBox(height: 18),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.blueGrey.shade50,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Column(
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'Funding progress',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                      Text(
                        '${request.fundingPercentage.toStringAsFixed(0)}%',
                        style: const TextStyle(fontWeight: FontWeight.w800),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Semantics(
                    label: 'Help request funding progress',
                    value:
                        '${request.fundingPercentage.toStringAsFixed(0)}% funded',
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(99),
                      child: LinearProgressIndicator(
                        value: progress,
                        minHeight: 8,
                        backgroundColor: Colors.blueGrey.shade200,
                        color: AppTheme.primary,
                      ),
                    ),
                  ),
                  const SizedBox(height: 9),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Received ${_money(request.receivedAmount)}'),
                      Text('Remaining ${_money(request.remainingAmount)}'),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            Wrap(
              spacing: 10,
              runSpacing: 8,
              children: [
                OutlinedButton.icon(
                  onPressed: () =>
                      context.go('/user/help-requests/${request.id}/documents'),
                  icon: const Icon(Icons.folder_outlined),
                  label: const Text('Documents'),
                ),
                if (request.verificationStatus != 'CLOSED')
                  OutlinedButton.icon(
                    onPressed: closing ? null : onClose,
                    icon: closing
                        ? const SizedBox(
                            width: 17,
                            height: 17,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.close),
                    label: Text(closing ? 'Closing...' : 'Close request'),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge({required this.status, required this.color});

  final String status;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        status,
        style: TextStyle(
          color: color,
          fontSize: 11,
          fontWeight: FontWeight.w800,
        ),
      ),
    );
  }
}

class _InfoChip extends StatelessWidget {
  const _InfoChip({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
      decoration: BoxDecoration(
        color: Colors.blueGrey.shade50,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: Theme.of(
          context,
        ).textTheme.labelMedium?.copyWith(fontWeight: FontWeight.w700),
      ),
    );
  }
}

class _EmptyRequests extends StatelessWidget {
  const _EmptyRequests();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(34),
        child: Column(
          children: [
            const Icon(Icons.assignment_outlined, size: 52),
            const SizedBox(height: 14),
            Text(
              'No help requests yet',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'Your requests will appear here after you create one.',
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
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.red.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.red.shade200),
      ),
      child: Text(message, style: TextStyle(color: Colors.red.shade800)),
    );
  }
}

Color _statusColor(String status) {
  switch (status) {
    case 'VERIFIED':
      return Colors.blue.shade700;
    case 'REJECTED':
      return Colors.red.shade700;
    case 'CLOSED':
      return Colors.blueGrey.shade700;
    default:
      return Colors.amber.shade800;
  }
}

String _money(double value) => '₹${value.toStringAsFixed(2)}';
