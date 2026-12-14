import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../auth/application/auth_controller.dart';
import '../../charities/data/charity_models.dart';
import '../../charities/data/charity_repository.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../../help_requests/data/help_request_repository.dart';
import '../data/payment_gateway.dart';
import '../data/payment_models.dart';
import '../data/payment_repository.dart';

enum DirectDonationTargetType { charity, helpRequest }

class DirectDonationPage extends ConsumerStatefulWidget {
  const DirectDonationPage({
    required this.targetId,
    required this.targetType,
    this.initialHelpRequest,
    super.key,
  });

  final int targetId;
  final DirectDonationTargetType targetType;
  final HelpRequestSummary? initialHelpRequest;

  @override
  ConsumerState<DirectDonationPage> createState() => _DirectDonationPageState();
}

class _DirectDonationPageState extends ConsumerState<DirectDonationPage> {
  final _formKey = GlobalKey<FormState>();
  final _amountController = TextEditingController();
  final _messageController = TextEditingController();
  final _fcraDeclarationController = TextEditingController();
  late final RazorpayGateway _gateway;

  CharitySummary? _charity;
  HelpRequestSummary? _helpRequest;
  DonationPaymentReceipt? _receipt;
  PaymentCapabilities _capabilities = PaymentCapabilities.safeDefault;
  String? _error;
  String? _statusMessage;
  bool _loading = true;
  bool _capabilitiesLoading = true;
  bool _submitting = false;
  bool _isAnonymous = false;
  bool _isPublic = false;
  String _donorCountryCode = 'IN';

  String get _donationType =>
      widget.targetType == DirectDonationTargetType.charity
      ? 'CHARITY'
      : 'HELP_REQUEST';

  String get _title =>
      _charity?.organizationName ?? _helpRequest?.title ?? 'Donation';

  String get _subtitle {
    if (_charity != null) return _charity!.locationLabel;
    final request = _helpRequest;
    if (request == null) return '';
    return [
      request.fullName,
      request.city,
      request.state,
    ].whereType<String>().where((value) => value.trim().isNotEmpty).join(' · ');
  }

  bool get _canReceiveDonations {
    if (_charity != null) {
      return _charity!.isVerified && !_charity!.isBlocked;
    }
    return _helpRequest?.canReceiveDonations == true &&
        _helpRequest?.isBlocked != true;
  }

  @override
  void initState() {
    super.initState();
    _gateway = RazorpayGateway();
    _helpRequest = widget.initialHelpRequest;
    Future<void>.microtask(() async {
      await Future.wait([_loadTarget(), _loadCapabilities()]);
    });
  }

  @override
  void dispose() {
    _gateway.dispose();
    _amountController.dispose();
    _messageController.dispose();
    _fcraDeclarationController.dispose();
    super.dispose();
  }

  Future<void> _loadTarget() async {
    try {
      if (widget.targetType == DirectDonationTargetType.charity) {
        final charity = await ref
            .read(charityRepositoryProvider)
            .loadCharity(widget.targetId);
        if (!mounted) return;
        setState(() {
          _charity = charity;
          _loading = false;
        });
      } else if (_helpRequest == null) {
        final request = await ref
            .read(helpRequestRepositoryProvider)
            .loadPublicRequest(widget.targetId);
        if (!mounted) return;
        setState(() {
          _helpRequest = request;
          _loading = false;
        });
      } else {
        if (mounted) setState(() => _loading = false);
      }
    } on CharityFailure catch (error) {
      _setLoadError(error.message);
    } on HelpRequestFailure catch (error) {
      _setLoadError(error.message);
    }
  }

  void _setLoadError(String message) {
    if (!mounted) return;
    setState(() {
      _error = message;
      _loading = false;
    });
  }

  Future<void> _loadCapabilities() async {
    try {
      final capabilities = await ref
          .read(paymentRepositoryProvider)
          .loadCapabilities();
      if (!mounted) return;
      setState(() {
        _capabilities = capabilities;
        _capabilitiesLoading = false;
      });
    } on PaymentFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _capabilitiesLoading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _createMockDonation() async {
    if (!_validateForm()) return;
    setState(() {
      _submitting = true;
      _error = null;
      _statusMessage = 'Recording the development donation...';
    });

    try {
      final receipt = await ref
          .read(paymentRepositoryProvider)
          .createMockDonation(
            donationType: _donationType,
            targetId: widget.targetId,
            amount: double.parse(_amountController.text.trim()),
            message: _messageController.text,
            isAnonymous: _isAnonymous,
            isPublic: _isPublic,
            donorCountryCode: _donorCountryCode,
            fcraDeclaration: _fcraDeclarationController.text,
          );
      if (!mounted) return;
      setState(() {
        _receipt = receipt;
        _submitting = false;
        _statusMessage = receipt.isSuccessful
            ? 'Donation recorded successfully.'
            : 'Donation is waiting for confirmation.';
      });
    } on PaymentFailure catch (error) {
      _setPaymentError(error.message);
    }
  }

  Future<void> _startRazorpayDonation() async {
    if (!_validateForm()) return;
    if (kIsWeb) {
      _setPaymentError(
        'Native Razorpay checkout is available in Android and iOS Flutter builds. Use the web client for browser payments.',
      );
      return;
    }

    final user = ref.read(authControllerProvider).user;
    if (user == null) {
      _setPaymentError('Please sign in again before starting a donation.');
      return;
    }

    setState(() {
      _submitting = true;
      _error = null;
      _statusMessage = 'Creating a secure Razorpay order...';
    });

    try {
      final idempotencyKey =
          'flutter-${widget.targetType.name}-${widget.targetId}-${DateTime.now().microsecondsSinceEpoch}';
      final order = await ref
          .read(paymentRepositoryProvider)
          .createOrder(
            donationType: _donationType,
            targetId: widget.targetId,
            amount: double.parse(_amountController.text.trim()),
            message: _messageController.text,
            isAnonymous: _isAnonymous,
            isPublic: _isPublic,
            donorCountryCode: _donorCountryCode,
            fcraDeclaration: _fcraDeclarationController.text,
            idempotencyKey: idempotencyKey,
          );
      if (!mounted) return;
      setState(() {
        _statusMessage = 'Complete the payment in the Razorpay checkout.';
      });
      _gateway.open(
        keyId: order.keyId,
        amountInMinorUnits: order.amountInMinorUnits,
        currency: order.currency,
        orderId: order.orderId,
        description: _title,
        donorName: user.displayName,
        donorEmail: user.email,
        donorPhone: user.phoneNumber ?? '',
        notes: {
          'donation_id': '${order.donationId}',
          'transaction_id': order.transactionId,
        },
        onSuccess: (payment) => _verifyPayment(order, payment),
        onError: _handleGatewayError,
      );
    } on PaymentFailure catch (error) {
      _setPaymentError(error.message);
    }
  }

  bool _validateForm() {
    if (!_formKey.currentState!.validate()) return false;
    if (!_canReceiveDonations) {
      _setPaymentError(
        'This donation target is not currently accepting donations.',
      );
      return false;
    }
    return true;
  }

  Future<void> _verifyPayment(
    RazorpayOrder order,
    PaymentGatewaySuccess payment,
  ) async {
    if (!mounted) return;
    setState(() {
      _statusMessage = 'Verifying your payment securely...';
      _error = null;
    });
    try {
      final receipt = await ref
          .read(paymentRepositoryProvider)
          .verifyPayment(donationId: order.donationId, payment: payment);
      if (!mounted) return;
      setState(() {
        _receipt = receipt;
        _submitting = false;
        _statusMessage = receipt.isSuccessful
            ? 'Donation recorded successfully.'
            : 'Payment received and is being reconciled.';
      });
    } on PaymentFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = error.message;
        _statusMessage =
            'Payment completed, but confirmation needs another check.';
      });
    }
  }

  void _handleGatewayError(String message) {
    if (!mounted) return;
    setState(() {
      _submitting = false;
      _error = message;
      _statusMessage =
          'The donation order remains pending until the payment is reconciled.';
    });
  }

  void _setPaymentError(String message) {
    if (!mounted) return;
    setState(() {
      _submitting = false;
      _error = message;
      _statusMessage = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_loading && _charity == null && _helpRequest == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    if (_error != null && _charity == null && _helpRequest == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Donate')),
        body: Center(child: Text(_error!)),
      );
    }

    final canUseMock = _capabilities.canUseMock(_donationType);
    final canUseLive = _capabilities.supports(_donationType);
    final canDonate = canUseMock || canUseLive;
    final receipt = _receipt;

    return Scaffold(
      appBar: AppBar(title: Text('Donate to $_title')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 680),
            child: Form(
              key: _formKey,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _TargetCard(
                    title: _title,
                    subtitle: _subtitle,
                    description: _charity?.mission ?? _helpRequest?.reason,
                  ),
                  const SizedBox(height: 16),
                  if (_capabilitiesLoading) const LinearProgressIndicator(),
                  if (!_capabilitiesLoading && !canDonate)
                    _NoticeCard(
                      message: _capabilities.message,
                      color: Colors.amber,
                    ),
                  if (!_capabilitiesLoading && !canDonate)
                    const SizedBox(height: 16),
                  if (_error != null) ...[
                    _NoticeCard(message: _error!, color: Colors.red),
                    const SizedBox(height: 16),
                  ],
                  if (_statusMessage != null) ...[
                    _NoticeCard(
                      message: _statusMessage!,
                      color: AppTheme.primary,
                    ),
                    const SizedBox(height: 16),
                  ],
                  TextFormField(
                    controller: _amountController,
                    enabled: receipt == null,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    decoration: const InputDecoration(
                      labelText: 'Donation amount',
                      prefixText: 'INR ',
                      helperText: 'Minimum donation: INR 1.00',
                    ),
                    validator: (value) {
                      final amount = double.tryParse(value?.trim() ?? '');
                      if (amount == null || amount < 1) {
                        return 'Enter an amount of at least INR 1.00.';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 16),
                  DropdownButtonFormField<String>(
                    initialValue: _donorCountryCode,
                    decoration: const InputDecoration(
                      labelText: 'Donor source country',
                    ),
                    items: const [
                      DropdownMenuItem(
                        value: 'IN',
                        child: Text('India (domestic source)'),
                      ),
                      DropdownMenuItem(
                        value: 'US',
                        child: Text('United States'),
                      ),
                      DropdownMenuItem(
                        value: 'GB',
                        child: Text('United Kingdom'),
                      ),
                      DropdownMenuItem(
                        value: 'AE',
                        child: Text('United Arab Emirates'),
                      ),
                      DropdownMenuItem(value: 'SG', child: Text('Singapore')),
                      DropdownMenuItem(value: 'AU', child: Text('Australia')),
                      DropdownMenuItem(
                        value: 'ZZ',
                        child: Text('Other foreign source'),
                      ),
                    ],
                    onChanged: receipt == null
                        ? (value) =>
                              setState(() => _donorCountryCode = value ?? 'IN')
                        : null,
                  ),
                  if (_donorCountryCode != 'IN') ...[
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _fcraDeclarationController,
                      enabled: receipt == null,
                      maxLines: 3,
                      maxLength: 2000,
                      decoration: const InputDecoration(
                        labelText: 'FCRA donor declaration',
                        helperText:
                            'Foreign-source donations require the receiving charity to review the donor declaration.',
                        alignLabelWithHint: true,
                      ),
                      validator: (value) {
                        if (_donorCountryCode != 'IN' &&
                            (value?.trim().isEmpty ?? true)) {
                          return 'Enter the foreign-source donor declaration.';
                        }
                        return null;
                      },
                    ),
                  ],
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: _messageController,
                    enabled: receipt == null,
                    maxLines: 3,
                    maxLength: 1000,
                    decoration: const InputDecoration(
                      labelText: 'Message (optional)',
                      alignLabelWithHint: true,
                    ),
                  ),
                  const SizedBox(height: 8),
                  SwitchListTile.adaptive(
                    value: _isAnonymous,
                    onChanged: receipt == null
                        ? (value) => setState(() => _isAnonymous = value)
                        : null,
                    title: const Text('Donate anonymously'),
                    contentPadding: EdgeInsets.zero,
                  ),
                  SwitchListTile.adaptive(
                    value: _isPublic,
                    onChanged: receipt == null
                        ? (value) => setState(() => _isPublic = value)
                        : null,
                    title: const Text('Show in public ledger'),
                    contentPadding: EdgeInsets.zero,
                  ),
                  const SizedBox(height: 12),
                  if (receipt == null) ...[
                    if (canUseMock)
                      FilledButton.icon(
                        onPressed: _submitting ? null : _createMockDonation,
                        icon: const Icon(Icons.science_outlined),
                        label: Text(
                          _submitting
                              ? 'Processing...'
                              : 'Record demo donation',
                        ),
                      ),
                    if (canUseMock && canUseLive) const SizedBox(height: 10),
                    if (canUseLive)
                      FilledButton.icon(
                        onPressed: _submitting ? null : _startRazorpayDonation,
                        icon: const Icon(Icons.lock_outline),
                        label: Text(
                          _submitting
                              ? 'Starting payment...'
                              : 'Pay with Razorpay',
                        ),
                      ),
                  ] else
                    _ReceiptCard(receipt: receipt),
                  const SizedBox(height: 16),
                  const Text(
                    'The backend remains the source of truth: live payments are created and marked successful only after Razorpay signature verification.',
                    style: TextStyle(color: Colors.blueGrey, height: 1.45),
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

class _TargetCard extends StatelessWidget {
  const _TargetCard({
    required this.title,
    required this.subtitle,
    this.description,
  });

  final String title;
  final String subtitle;
  final String? description;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800),
            ),
            if (subtitle.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(subtitle, style: const TextStyle(color: AppTheme.primary)),
            ],
            if (description != null && description!.trim().isNotEmpty) ...[
              const SizedBox(height: 12),
              Text(
                description!,
                maxLines: 5,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(color: Colors.blueGrey.shade700, height: 1.45),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _NoticeCard extends StatelessWidget {
  const _NoticeCard({required this.message, required this.color});

  final String message;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: color.withValues(alpha: 0.10),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Text(message, style: TextStyle(color: color)),
      ),
    );
  }
}

class _ReceiptCard extends StatelessWidget {
  const _ReceiptCard({required this.receipt});

  final DonationPaymentReceipt receipt;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Theme.of(context).colorScheme.primaryContainer,
      child: ListTile(
        leading: const Icon(Icons.verified_outlined),
        title: Text(
          receipt.isSuccessful ? 'Donation successful' : 'Donation pending',
        ),
        subtitle: Text(
          'Transaction ${receipt.transactionId} · INR ${receipt.amount.toStringAsFixed(2)}',
        ),
      ),
    );
  }
}
