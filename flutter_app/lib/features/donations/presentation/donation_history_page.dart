import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../auth/application/auth_controller.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../../payments/data/payment_gateway.dart';
import '../../payments/data/payment_models.dart';
import '../../payments/data/payment_repository.dart';
import '../data/donation_history_repository.dart';
import '../data/refund_models.dart';

class DonationHistoryPage extends ConsumerStatefulWidget {
  const DonationHistoryPage({super.key});

  @override
  ConsumerState<DonationHistoryPage> createState() =>
      _DonationHistoryPageState();
}

class _DonationHistoryPageState extends ConsumerState<DonationHistoryPage> {
  List<DonationSummary> _donations = const [];
  List<RefundRequestSummary> _refundRequests = const [];
  String? _error;
  String? _success;
  int? _downloadingReceiptId;
  int? _processingPaymentId;
  bool _loading = true;
  late final RazorpayGateway _gateway;

  @override
  void initState() {
    super.initState();
    _gateway = RazorpayGateway();
    Future<void>.microtask(_loadAll);
  }

  @override
  void dispose() {
    _gateway.dispose();
    super.dispose();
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

  Future<void> _loadAll() async {
    await _loadHistory();
    await _loadRefundRequests();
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

  Future<void> _loadRefundRequests() async {
    try {
      final requests = await ref
          .read(donationHistoryRepositoryProvider)
          .loadRefundRequests();
      if (!mounted) return;
      setState(() => _refundRequests = requests);
    } on DonationHistoryFailure catch (error) {
      if (!mounted) return;
      setState(() => _error = error.message);
    }
  }

  RefundRequestSummary? _refundFor(int donationId) {
    for (final request in _refundRequests) {
      if (request.donationId == donationId) return request;
    }
    return null;
  }

  Future<void> _requestRefund(DonationSummary donation) async {
    final controller = TextEditingController();
    final reason = await showDialog<String>(
      context: context,
      builder: (dialogContext) {
        String? validationError;
        return StatefulBuilder(
          builder: (context, setDialogState) => AlertDialog(
            title: const Text('Request a donation refund'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  'Your request for ${_money(donation.amount)} on ${donation.transactionId} will go through charity and administrator review.',
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: controller,
                  maxLines: 4,
                  maxLength: 2000,
                  decoration: InputDecoration(
                    labelText: 'Refund reason',
                    hintText: 'Explain why you need the refund.',
                    errorText: validationError,
                    alignLabelWithHint: true,
                  ),
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(dialogContext).pop(),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: () {
                  final value = controller.text.trim();
                  if (value.length < 10) {
                    setDialogState(
                      () => validationError =
                          'Please provide at least 10 characters.',
                    );
                    return;
                  }
                  Navigator.of(dialogContext).pop(value);
                },
                child: const Text('Submit request'),
              ),
            ],
          ),
        );
      },
    );
    controller.dispose();
    if (reason == null || !mounted) return;

    setState(() {
      _processingPaymentId = donation.id;
      _error = null;
      _success = null;
    });
    try {
      final request = await ref
          .read(donationHistoryRepositoryProvider)
          .requestRefund(donationId: donation.id, reason: reason);
      if (!mounted) return;
      setState(() {
        _refundRequests = [
          request,
          ..._refundRequests.where((item) => item.donationId != donation.id),
        ];
        _processingPaymentId = null;
        _success = 'Refund request submitted for review.';
      });
    } on DonationHistoryFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _processingPaymentId = null;
        _error = error.message;
      });
    }
  }

  Future<void> _checkPaymentStatus(DonationSummary donation) async {
    setState(() {
      _processingPaymentId = donation.id;
      _error = null;
      _success = null;
    });

    try {
      final receipt = await ref
          .read(paymentRepositoryProvider)
          .reconcilePayment(donationId: donation.id);
      if (!mounted) return;
      setState(() {
        _processingPaymentId = null;
        _success = receipt.isSuccessful
            ? 'Payment confirmed successfully.'
            : 'Payment is still waiting for gateway confirmation.';
      });
      await _loadHistory();
    } on PaymentFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _processingPaymentId = null;
        _error = error.message;
      });
    }
  }

  Future<void> _retryPayment(DonationSummary donation) async {
    if (kIsWeb) {
      setState(() {
        _error =
            'Payment recovery is available in the Android and iOS Flutter apps.';
      });
      return;
    }

    final user = ref.read(authControllerProvider).user;
    if (user == null) {
      setState(() {
        _error = 'Please sign in again before retrying this payment.';
      });
      return;
    }

    setState(() {
      _processingPaymentId = donation.id;
      _error = null;
      _success = null;
    });

    try {
      final order = await ref
          .read(paymentRepositoryProvider)
          .retryPayment(donationId: donation.id);
      if (!mounted) return;
      setState(() {
        _success = 'Complete the payment in the Razorpay checkout.';
      });
      _gateway.open(
        keyId: order.keyId,
        amountInMinorUnits: order.amountInMinorUnits,
        currency: order.currency,
        orderId: order.orderId,
        description: donation.destination,
        donorName: user.displayName,
        donorEmail: user.email,
        donorPhone: user.phoneNumber ?? '',
        notes: {
          'donation_id': '${order.donationId}',
          'transaction_id': order.transactionId,
          'recovery': 'true',
        },
        onSuccess: (payment) => _verifyRecoveredPayment(order, payment),
        onError: _handleGatewayError,
      );
    } on PaymentFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _processingPaymentId = null;
        _error = error.message;
      });
    }
  }

  Future<void> _verifyRecoveredPayment(
    RazorpayOrder order,
    PaymentGatewaySuccess payment,
  ) async {
    try {
      final receipt = await ref
          .read(paymentRepositoryProvider)
          .verifyPayment(donationId: order.donationId, payment: payment);
      if (!mounted) return;
      setState(() {
        _processingPaymentId = null;
        _success = receipt.isSuccessful
            ? 'Donation recorded successfully.'
            : 'Payment received and is being reconciled.';
      });
      await _loadHistory();
    } on PaymentFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _processingPaymentId = null;
        _error = error.message;
        _success = 'Payment completed, but confirmation needs another check.';
      });
    }
  }

  void _handleGatewayError(String message) {
    if (!mounted) return;
    setState(() {
      _processingPaymentId = null;
      _error = message;
      _success =
          'The donation remains pending until the payment is reconciled.';
    });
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
            onPressed: _loading ? null : _loadAll,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && _donations.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadAll,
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
                                  refundRequest: _refundFor(donation.id),
                                  isDownloading:
                                      _downloadingReceiptId == donation.id,
                                  isProcessingPayment:
                                      _processingPaymentId == donation.id,
                                  onDownload: donation.receiptAvailable
                                      ? () => _downloadReceipt(donation)
                                      : null,
                                  onCheckPayment: donation.status == 'PENDING'
                                      ? () => _checkPaymentStatus(donation)
                                      : null,
                                  onRetryPayment:
                                      const {
                                        'PENDING',
                                        'FAILED',
                                        'CANCELLED',
                                      }.contains(donation.status)
                                      ? () => _retryPayment(donation)
                                      : null,
                                  onRequestRefund: donation.status == 'SUCCESS'
                                      ? () => _requestRefund(donation)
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
    required this.refundRequest,
    required this.isDownloading,
    required this.isProcessingPayment,
    required this.onDownload,
    required this.onCheckPayment,
    required this.onRetryPayment,
    required this.onRequestRefund,
  });

  final DonationSummary donation;
  final RefundRequestSummary? refundRequest;
  final bool isDownloading;
  final bool isProcessingPayment;
  final VoidCallback? onDownload;
  final VoidCallback? onCheckPayment;
  final VoidCallback? onRetryPayment;
  final VoidCallback? onRequestRefund;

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
            if (donation.taxReceiptNumber != null) ...[
              const SizedBox(height: 12),
              Text(
                '80G receipt ${donation.taxReceiptNumber} · ${_taxReceiptLabel(donation.taxReceiptDeliveryStatus)}',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: Colors.green.shade700,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
            if (refundRequest != null) ...[
              const SizedBox(height: 12),
              _RefundStatus(
                request: refundRequest!,
                canRequestAgain: refundRequest!.canRequestAgain,
                onRequestAgain: onRequestRefund,
              ),
            ] else if (onRequestRefund != null) ...[
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: isProcessingPayment ? null : onRequestRefund,
                icon: const Icon(Icons.currency_exchange_outlined),
                label: const Text('Request refund'),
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
            if (onCheckPayment != null || onRetryPayment != null) ...[
              const SizedBox(height: 12),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  if (onCheckPayment != null)
                    OutlinedButton.icon(
                      onPressed: isProcessingPayment ? null : onCheckPayment,
                      icon: isProcessingPayment
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.sync_outlined),
                      label: const Text('Check payment status'),
                    ),
                  if (onRetryPayment != null)
                    FilledButton.icon(
                      onPressed: isProcessingPayment ? null : onRetryPayment,
                      icon: const Icon(Icons.refresh_outlined),
                      label: const Text('Retry payment'),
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

class _RefundStatus extends StatelessWidget {
  const _RefundStatus({
    required this.request,
    required this.canRequestAgain,
    required this.onRequestAgain,
  });

  final RefundRequestSummary request;
  final bool canRequestAgain;
  final VoidCallback? onRequestAgain;

  @override
  Widget build(BuildContext context) {
    final color = request.isInProgress
        ? Colors.orange.shade800
        : request.status == 'COMPLETED'
        ? Colors.green.shade700
        : Colors.red.shade700;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.22)),
      ),
      child: Wrap(
        spacing: 10,
        runSpacing: 8,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text(
            'Refund: ${request.statusLabel}',
            style: TextStyle(color: color, fontWeight: FontWeight.w800),
          ),
          if (canRequestAgain && onRequestAgain != null)
            OutlinedButton(
              onPressed: onRequestAgain,
              child: const Text('Request again'),
            ),
        ],
      ),
    );
  }
}

String _taxReceiptLabel(String? status) {
  switch (status) {
    case 'SENT':
      return 'emailed';
    case 'PENDING':
      return 'delivery pending';
    case 'FAILED':
      return 'delivery failed';
    default:
      return 'available';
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
