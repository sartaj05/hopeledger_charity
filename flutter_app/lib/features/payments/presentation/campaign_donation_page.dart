import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../auth/application/auth_controller.dart';
import '../../auth/data/auth_models.dart';
import '../../campaigns/data/campaign_models.dart';
import '../../campaigns/data/campaign_repository.dart';
import '../../donations/data/recurring_models.dart';
import '../../donations/data/recurring_repository.dart';
import '../data/payment_gateway.dart';
import '../data/payment_models.dart';
import '../data/payment_repository.dart';

class CampaignDonationPage extends ConsumerStatefulWidget {
  const CampaignDonationPage({
    required this.campaignId,
    this.initialCampaign,
    super.key,
  });

  final int campaignId;
  final CampaignSummary? initialCampaign;

  @override
  ConsumerState<CampaignDonationPage> createState() =>
      _CampaignDonationPageState();
}

class _CampaignDonationPageState extends ConsumerState<CampaignDonationPage> {
  final _formKey = GlobalKey<FormState>();
  final _amountController = TextEditingController();
  final _messageController = TextEditingController();
  final _fcraDeclarationController = TextEditingController();
  late final RazorpayGateway _gateway;

  CampaignSummary? _campaign;
  DonationPaymentReceipt? _receipt;
  RecurringDonation? _recurringDonation;
  String? _error;
  String? _statusMessage;
  bool _loading = true;
  bool _paymentCapabilitiesLoading = true;
  bool _submitting = false;
  bool _isAnonymous = false;
  bool _isPublic = false;
  bool _isRecurring = false;
  String _donorCountryCode = 'IN';
  String _frequency = 'MONTHLY';
  PaymentCapabilities _paymentCapabilities = PaymentCapabilities.safeDefault;

  @override
  void initState() {
    super.initState();
    _gateway = RazorpayGateway();
    _loadPaymentCapabilities();
    _campaign = widget.initialCampaign;
    if (_campaign != null) {
      _loading = false;
    } else {
      _loadCampaign();
    }
  }

  @override
  void dispose() {
    _gateway.dispose();
    _amountController.dispose();
    _messageController.dispose();
    _fcraDeclarationController.dispose();
    super.dispose();
  }

  Future<void> _loadCampaign() async {
    try {
      final campaign = await ref
          .read(campaignRepositoryProvider)
          .loadPublicCampaign(widget.campaignId);
      if (!mounted) return;
      setState(() {
        _campaign = campaign;
        _loading = false;
      });
    } on CampaignFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  Future<void> _loadPaymentCapabilities() async {
    try {
      final capabilities = await ref
          .read(paymentRepositoryProvider)
          .loadCapabilities();
      if (!mounted) return;
      setState(() {
        _paymentCapabilities = capabilities;
        _paymentCapabilitiesLoading = false;
        if (!capabilities.recurringEnabled) {
          _isRecurring = false;
        }
      });
    } on PaymentFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _paymentCapabilitiesLoading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _startPayment() async {
    if (!_formKey.currentState!.validate()) return;
    final campaign = _campaign;
    final user = ref.read(authControllerProvider).user;
    if (campaign == null || user == null || kIsWeb) return;

    if (!_paymentCapabilities.supports('CAMPAIGN')) {
      setState(() => _error = _paymentCapabilities.message);
      return;
    }

    final amount = double.parse(_amountController.text.trim());
    if (_isRecurring) {
      await _startRecurringPayment(
        campaign: campaign,
        user: user,
        amount: amount,
      );
      return;
    }
    setState(() {
      _submitting = true;
      _statusMessage = 'Creating a secure Razorpay order...';
      _error = null;
    });

    try {
      final order = await ref
          .read(paymentRepositoryProvider)
          .createCampaignOrder(
            campaignId: campaign.id,
            amount: amount,
            message: _messageController.text,
            isAnonymous: _isAnonymous,
            isPublic: _isPublic,
            donorCountryCode: _donorCountryCode,
            fcraDeclaration: _fcraDeclarationController.text,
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
        description: campaign.title,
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
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = error.message;
        _statusMessage = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = 'Unable to start this payment. Please try again.';
        _statusMessage = null;
      });
    }
  }

  Future<void> _startRecurringPayment({
    required CampaignSummary campaign,
    required AuthUser user,
    required double amount,
  }) async {
    if (!_paymentCapabilities.recurringEnabled) {
      setState(() => _error = _paymentCapabilities.message);
      return;
    }
    setState(() {
      _submitting = true;
      _statusMessage = 'Preparing recurring authorization...';
      _error = null;
    });

    try {
      final subscription = await ref
          .read(recurringDonationRepositoryProvider)
          .createCampaignSubscription(
            campaignId: campaign.id,
            amount: amount,
            frequency: _frequency,
            message: _messageController.text,
            isAnonymous: _isAnonymous,
            isPublic: _isPublic,
          );

      if (!mounted) return;
      setState(() {
        _statusMessage =
            'Authorize your ${subscription.frequencyLabel.toLowerCase()} donation in Razorpay.';
      });
      _gateway.open(
        keyId: subscription.keyId,
        currency: 'INR',
        subscriptionId: subscription.subscriptionId,
        description: 'Recurring support for ${campaign.title}',
        donorName: user.displayName,
        donorEmail: user.email,
        donorPhone: user.phoneNumber ?? '',
        notes: {'recurring_donation_id': '${subscription.recurringDonationId}'},
        onSuccess: (payment) => _verifyRecurringPayment(subscription, payment),
        onError: _handleGatewayError,
      );
    } on RecurringDonationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = error.message;
        _statusMessage = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = 'Unable to start recurring authorization. Please try again.';
        _statusMessage = null;
      });
    }
  }

  Future<void> _verifyRecurringPayment(
    RazorpaySubscription subscription,
    PaymentGatewaySuccess payment,
  ) async {
    if (!mounted) return;
    setState(() {
      _statusMessage = 'Activating your recurring donation securely...';
      _error = null;
    });

    try {
      final result = await ref
          .read(recurringDonationRepositoryProvider)
          .verifyAuthorization(
            recurringDonationId: subscription.recurringDonationId,
            payment: payment,
          );
      if (!mounted) return;
      setState(() {
        _recurringDonation = result.recurringDonation;
        _receipt = result.donation;
        _submitting = false;
        _statusMessage =
            'Recurring donation activated. You can pause or cancel it from your donor workspace.';
      });
    } on RecurringDonationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = error.message;
        _statusMessage =
            'Authorization completed, but confirmation needs another check.';
      });
    }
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
      _statusMessage = _isRecurring
          ? 'The recurring schedule remains pending until authorization is confirmed.'
          : 'The donation order remains pending until the payment is reconciled.';
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_loading && _campaign == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    if (_error != null && _campaign == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Donate')),
        body: Center(child: Text(_error!)),
      );
    }

    final campaign = _campaign!;
    final receipt = _receipt;

    return Scaffold(
      appBar: AppBar(title: const Text('Donate to campaign')),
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
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            campaign.title,
                            style: Theme.of(context).textTheme.headlineSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            campaign.displayCharityName,
                            style: TextStyle(
                              color: AppTheme.primary,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            'Your donation will be created as a pending ledger record and marked successful only after the backend verifies Razorpay’s signature.',
                            style: TextStyle(
                              color: Colors.blueGrey.shade700,
                              height: 1.45,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  if (kIsWeb)
                    Card(
                      color: Theme.of(context).colorScheme.tertiaryContainer,
                      child: const Padding(
                        padding: EdgeInsets.all(18),
                        child: Text(
                          'Native Razorpay checkout is available in Android and iOS Flutter builds. For browser donations, use the HopeLedger web client.',
                        ),
                      ),
                    ),
                  if (kIsWeb) const SizedBox(height: 16),
                  if (_paymentCapabilitiesLoading)
                    const LinearProgressIndicator(),
                  if (!_paymentCapabilitiesLoading &&
                      !_paymentCapabilities.supports('CAMPAIGN'))
                    Card(
                      color: Colors.amber.shade50,
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Text(
                          _paymentCapabilities.message,
                          style: TextStyle(color: Colors.amber.shade900),
                        ),
                      ),
                    ),
                  if (!_paymentCapabilitiesLoading &&
                      !_paymentCapabilities.supports('CAMPAIGN'))
                    const SizedBox(height: 16),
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
                      DropdownMenuItem(value: 'IN', child: Text('India (domestic source)')),
                      DropdownMenuItem(value: 'US', child: Text('United States')),
                      DropdownMenuItem(value: 'GB', child: Text('United Kingdom')),
                      DropdownMenuItem(value: 'AE', child: Text('United Arab Emirates')),
                      DropdownMenuItem(value: 'SG', child: Text('Singapore')),
                      DropdownMenuItem(value: 'AU', child: Text('Australia')),
                      DropdownMenuItem(value: 'ZZ', child: Text('Other foreign source')),
                    ],
                    onChanged: receipt == null
                        ? (value) => setState(() => _donorCountryCode = value ?? 'IN')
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
                        helperText: 'Foreign-source payments wait for charity FCRA review.',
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
                  if (_paymentCapabilities.recurringEnabled)
                    SwitchListTile.adaptive(
                      contentPadding: EdgeInsets.zero,
                      value: _isRecurring,
                      onChanged: receipt == null && !kIsWeb
                          ? (value) => setState(() => _isRecurring = value)
                          : null,
                      title: const Text('Make this a recurring donation'),
                      subtitle: const Text(
                        'Authorize a secure automatic contribution to this campaign.',
                      ),
                    )
                  else
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 8),
                      child: Text(
                        'Recurring donations are unavailable for the active settlement model.',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                  if (_isRecurring) ...[
                    DropdownButtonFormField<String>(
                      initialValue: _frequency,
                      decoration: const InputDecoration(
                        labelText: 'Donation frequency',
                      ),
                      items: const [
                        DropdownMenuItem(
                          value: 'MONTHLY',
                          child: Text('Monthly'),
                        ),
                        DropdownMenuItem(
                          value: 'YEARLY',
                          child: Text('Yearly'),
                        ),
                      ],
                      onChanged: receipt == null
                          ? (value) {
                              if (value != null) {
                                setState(() => _frequency = value);
                              }
                            }
                          : null,
                    ),
                    const SizedBox(height: 16),
                  ],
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
                  SwitchListTile.adaptive(
                    contentPadding: EdgeInsets.zero,
                    value: _isAnonymous,
                    onChanged: receipt == null
                        ? (value) => setState(() => _isAnonymous = value)
                        : null,
                    title: const Text('Donate anonymously'),
                    subtitle: const Text(
                      'Hide your donor name from public views.',
                    ),
                  ),
                  SwitchListTile.adaptive(
                    contentPadding: EdgeInsets.zero,
                    value: _isPublic,
                    onChanged: receipt == null
                        ? (value) => setState(() => _isPublic = value)
                        : null,
                    title: const Text('Show in public ledger'),
                    subtitle: const Text(
                      'Only the selected public donation fields are shown.',
                    ),
                  ),
                  const SizedBox(height: 12),
                  if (_statusMessage != null)
                    _StatusBanner(message: _statusMessage!, isError: false),
                  if (_error != null) ...[
                    const SizedBox(height: 10),
                    _StatusBanner(message: _error!, isError: true),
                  ],
                  if (receipt != null) ...[
                    const SizedBox(height: 10),
                    Card(
                      color: Theme.of(context).colorScheme.primaryContainer,
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Row(
                          children: [
                            Icon(
                              receipt.isSuccessful
                                  ? Icons.check_circle_outline
                                  : Icons.sync_outlined,
                              color: Theme.of(context).colorScheme.primary,
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Text(
                                'Transaction ${receipt.transactionId.isEmpty ? 'created' : receipt.transactionId}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    if (_recurringDonation != null) ...[
                      const SizedBox(height: 10),
                      Text(
                        '${_recurringDonation!.frequencyLabel} schedule active · next charge ${_date(_recurringDonation!.nextChargeAt)}',
                        textAlign: TextAlign.center,
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                    ],
                  ],
                  const SizedBox(height: 18),
                  FilledButton.icon(
                    onPressed: receipt == null &&
                            !_submitting &&
                            !kIsWeb &&
                            !_paymentCapabilitiesLoading &&
                            _paymentCapabilities.supports('CAMPAIGN')
                        ? _startPayment
                        : null,
                    icon: _submitting
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.lock_outline),
                    label: Text(
                      _submitting
                          ? 'Processing...'
                          : !_paymentCapabilities.supports('CAMPAIGN')
                          ? 'Payments unavailable'
                          : _isRecurring
                          ? 'Start recurring donation'
                          : 'Pay with Razorpay',
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    _isRecurring && _paymentCapabilities.recurringEnabled
                        ? 'You can pause or cancel recurring donations from your donor workspace.'
                        : 'You will return to this screen after HopeLedger verifies the payment.',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodySmall,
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

class _StatusBanner extends StatelessWidget {
  const _StatusBanner({required this.message, required this.isError});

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

String _date(DateTime? value) {
  if (value == null) return 'pending';
  final local = value.toLocal();
  return '${local.year}-${local.month.toString().padLeft(2, '0')}-${local.day.toString().padLeft(2, '0')}';
}
