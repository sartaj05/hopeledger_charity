import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../data/donation_history_repository.dart';

class DonationHistoryPage extends ConsumerStatefulWidget {
  const DonationHistoryPage({super.key});

  @override
  ConsumerState<DonationHistoryPage> createState() =>
      _DonationHistoryPageState();
}

class _DonationHistoryPageState extends ConsumerState<DonationHistoryPage> {
  List<DonationSummary> _donations = const [];
  String? _error;
  String? _success;
  int? _downloadingReceiptId;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadHistory);
  }

  Future<void> _loadHistory() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
        _success = null;
      });
    }

    try {
      final donations = await ref
          .read(donationHistoryRepositoryProvider)
          .loadHistory();
      if (!mounted) return;
      setState(() {
        _donations = donations;
        _loading = false;
      });
    } on DonationHistoryFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _downloadReceipt(DonationSummary donation) async {
    setState(() {
      _downloadingReceiptId = donation.id;
      _error = null;
      _success = null;
    });

    try {
      await ref
          .read(donationHistoryRepositoryProvider)
          .downloadReceipt(donation);
      if (!mounted) return;
      setState(() {
        _downloadingReceiptId = null;
        _success = 'Receipt saved successfully.';
      });
    } on DonationHistoryFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _downloadingReceiptId = null;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final successful = _donations
        .where((item) => item.status == 'SUCCESS')
        .length;
    final total = _donations.fold<double>(
      0,
      (sum, donation) => sum + donation.amount,
    );

    return Scaffold(
      appBar: AppBar(
        title: const Text('Donation history'),
        actions: [
          IconButton(
            tooltip: 'Refresh donations',
            onPressed: _loading ? null : _loadHistory,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && _donations.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadHistory,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 960),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          _HistoryIntro(
                            donationCount: _donations.length,
                            successfulCount: successful,
                            totalAmount: total,
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 14),
                            _MessageBanner(message: _error!, isError: true),
                          ],
                          if (_success != null) ...[
                            const SizedBox(height: 14),
                            _MessageBanner(message: _success!, isError: false),
                          ],
                          const SizedBox(height: 18),
                          if (_donations.isEmpty)
                            const _EmptyHistory()
                          else
                            for (final donation in _donations)
                              Padding(
                                padding: const EdgeInsets.only(bottom: 14),
                                child: _DonationHistoryCard(
                                  donation: donation,
                                  isDownloading:
                                      _downloadingReceiptId == donation.id,
                                  onDownload: donation.receiptAvailable
                                      ? () => _downloadReceipt(donation)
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

class _HistoryIntro extends StatelessWidget {
  const _HistoryIntro({
    required this.donationCount,
    required this.successfulCount,
    required this.totalAmount,
  });

  final int donationCount;
  final int successfulCount;
  final double totalAmount;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'My donations',
          style: Theme.of(
            context,
          ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 8),
        Text(
          'Review every contribution and save receipts for completed donations.',
          style: Theme.of(context).textTheme.bodyLarge?.copyWith(
            color: Colors.blueGrey.shade700,
            height: 1.45,
          ),
        ),
        const SizedBox(height: 18),
        LayoutBuilder(
          builder: (context, constraints) {
            final columns = constraints.maxWidth >= 720 ? 3 : 1;
            final spacing = 12 * (columns - 1);
            final width = (constraints.maxWidth - spacing) / columns;
            final cards = [
              _SummaryItem(
                label: 'Total donations',
                value: '$donationCount',
                icon: Icons.volunteer_activism_outlined,
              ),
              _SummaryItem(
                label: 'Successful',
                value: '$successfulCount',
                icon: Icons.check_circle_outline,
              ),
              _SummaryItem(
                label: 'Total amount',
                value: _money(totalAmount),
                icon: Icons.account_balance_wallet_outlined,
              ),
            ];
            return Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                for (final card in cards)
                  SizedBox(
                    width: width,
                    child: _SummaryCard(item: card),
                  ),
              ],
            );
          },
        ),
      ],
    );
  }
}

class _SummaryItem {
  const _SummaryItem({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.item});

  final _SummaryItem item;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Icon(item.icon, color: AppTheme.primary),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    item.label,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    item.value,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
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

class _DonationHistoryCard extends StatelessWidget {
  const _DonationHistoryCard({
    required this.donation,
    required this.isDownloading,
    required this.onDownload,
  });

  final DonationSummary donation;
  final bool isDownloading;
  final VoidCallback? onDownload;

  @override
  Widget build(BuildContext context) {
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
                  backgroundColor: Theme.of(
                    context,
                  ).colorScheme.primaryContainer,
                  child: Icon(
                    Icons.volunteer_activism_outlined,
                    color: Theme.of(context).colorScheme.onPrimaryContainer,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        donation.destination,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        donation.transactionId,
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: Colors.blueGrey.shade600,
                        ),
                      ),
                    ],
                  ),
                ),
                Text(
                  _money(donation.amount),
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    color: AppTheme.primary,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Wrap(
              spacing: 10,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                _StatusChip(status: donation.status),
                Text(
                  _date(donation.donatedAt ?? donation.createdAt),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                if (donation.receiverType != null)
                  Text(
                    donation.receiverType!,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
              ],
            ),
            if (donation.message?.isNotEmpty == true) ...[
              const SizedBox(height: 12),
              Text(
                '“${donation.message}”',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Colors.blueGrey.shade700,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ],
            const SizedBox(height: 16),
            Align(
              alignment: Alignment.centerLeft,
              child: onDownload == null
                  ? Text(
                      'Receipt available after successful payment.',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: Colors.blueGrey.shade500,
                      ),
                    )
                  : OutlinedButton.icon(
                      onPressed: isDownloading ? null : onDownload,
                      icon: isDownloading
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.download_outlined),
                      label: Text(
                        isDownloading ? 'Preparing...' : 'Save receipt',
                      ),
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final isSuccess = status == 'SUCCESS';
    final isRefunded = status == 'REFUNDED';
    final color = isSuccess
        ? Colors.green
        : isRefunded
        ? Colors.deepPurple
        : Colors.orange;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(99),
      ),
      child: Text(
        status,
        style: TextStyle(color: color.shade700, fontWeight: FontWeight.w800),
      ),
    );
  }
}

class _EmptyHistory extends StatelessWidget {
  const _EmptyHistory();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          children: [
            const Icon(Icons.receipt_long_outlined, size: 48),
            const SizedBox(height: 12),
            Text(
              'No donations yet',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'Completed and pending donations will appear here after checkout.',
              textAlign: TextAlign.center,
            ),
          ],
        ),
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
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isError ? scheme.errorContainer : scheme.secondaryContainer,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        message,
        style: TextStyle(
          color: isError
              ? scheme.onErrorContainer
              : scheme.onSecondaryContainer,
        ),
      ),
    );
  }
}

String _money(double value) => 'INR ${value.toStringAsFixed(2)}';

String _date(DateTime? value) {
  if (value == null) return 'Date pending';
  final day = value.day.toString().padLeft(2, '0');
  final month = value.month.toString().padLeft(2, '0');
  return '$day/$month/${value.year}';
}
