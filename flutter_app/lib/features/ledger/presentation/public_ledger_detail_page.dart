import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../data/ledger_models.dart';
import '../data/ledger_repository.dart';

class PublicLedgerDetailPage extends ConsumerStatefulWidget {
  const PublicLedgerDetailPage({
    required this.transactionId,
    this.initialEntry,
    super.key,
  });

  final String transactionId;
  final PublicLedgerEntry? initialEntry;

  @override
  ConsumerState<PublicLedgerDetailPage> createState() =>
      _PublicLedgerDetailPageState();
}

class _PublicLedgerDetailPageState
    extends ConsumerState<PublicLedgerDetailPage> {
  PublicLedgerEntry? _entry;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _entry = widget.initialEntry;
    Future<void>.microtask(_loadDetail);
  }

  Future<void> _loadDetail() async {
    if (mounted) setState(() => _loading = true);
    try {
      final entry = await ref
          .read(ledgerRepositoryProvider)
          .loadDetail(widget.transactionId);
      if (!mounted) return;
      setState(() {
        _entry = entry;
        _error = null;
        _loading = false;
      });
    } on LedgerFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final entry = _entry;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Ledger detail'),
        actions: [
          IconButton(
            tooltip: 'Refresh detail',
            onPressed: _loading ? null : _loadDetail,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && entry == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null && entry == null
          ? Center(child: Text(_error!, textAlign: TextAlign.center))
          : RefreshIndicator(
              onRefresh: _loadDetail,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 680),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          if (_loading) const LinearProgressIndicator(),
                          if (_error != null) ...[
                            _MessageBanner(message: _error!),
                            const SizedBox(height: 14),
                          ],
                          _DetailHeader(entry: entry!),
                          const SizedBox(height: 16),
                          _DetailField(
                            label: 'Transaction ID',
                            value: entry.transactionId,
                            strong: true,
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              Expanded(
                                child: _DetailField(
                                  label: 'Donation type',
                                  value: entry.donationTypeLabel,
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: _DetailField(
                                  label: 'Amount',
                                  value: _money(entry.amount),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              Expanded(
                                child: _DetailField(
                                  label: 'Donor display name',
                                  value: entry.donorDisplayName,
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: _DetailField(
                                  label: 'Receiver',
                                  value: entry.receiverDisplayName,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          Row(
                            children: [
                              Expanded(
                                child: _DetailField(
                                  label: 'Donation date',
                                  value: _date(entry.donatedAt),
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: _DetailField(
                                  label: 'Ledger created',
                                  value: _date(entry.createdAt),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 18),
                          Card(
                            color: Theme.of(
                              context,
                            ).colorScheme.primaryContainer,
                            child: Padding(
                              padding: const EdgeInsets.all(18),
                              child: Text(
                                'This record is public and read-only. It confirms that a successful public donation generated a HopeLedger entry.',
                                style: TextStyle(
                                  color: Theme.of(
                                    context,
                                  ).colorScheme.onPrimaryContainer,
                                  height: 1.45,
                                ),
                              ),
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

class _DetailHeader extends StatelessWidget {
  const _DetailHeader({required this.entry});

  final PublicLedgerEntry entry;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Row(
          children: [
            CircleAvatar(
              radius: 28,
              backgroundColor: Theme.of(context).colorScheme.primaryContainer,
              child: Icon(
                Icons.verified_outlined,
                color: Theme.of(context).colorScheme.onPrimaryContainer,
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Public ledger record',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    entry.receiverDisplayName,
                    style: TextStyle(
                      color: AppTheme.primary,
                      fontWeight: FontWeight.w700,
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

class _DetailField extends StatelessWidget {
  const _DetailField({
    required this.label,
    required this.value,
    this.strong = false,
  });

  final String label;
  final String value;
  final bool strong;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.pageBackground,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 5),
          Text(
            value,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              color: strong ? AppTheme.primary : Colors.blueGrey.shade900,
              fontWeight: FontWeight.w800,
            ),
          ),
        ],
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

String _date(DateTime? value) {
  if (value == null) return 'Not provided';
  final day = value.day.toString().padLeft(2, '0');
  final month = value.month.toString().padLeft(2, '0');
  return '$day/$month/${value.year}';
}
