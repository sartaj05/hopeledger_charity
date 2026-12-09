import 'dart:async';

import 'package:razorpay_flutter/razorpay_flutter.dart';

typedef PaymentSuccessHandler =
    Future<void> Function(PaymentGatewaySuccess response);
typedef PaymentErrorHandler = void Function(String message);

class PaymentGatewaySuccess {
  const PaymentGatewaySuccess({
    required this.orderId,
    required this.paymentId,
    required this.signature,
    this.subscriptionId = '',
  });

  final String orderId;
  final String paymentId;
  final String signature;
  final String subscriptionId;
}

class RazorpayGateway {
  RazorpayGateway() {
    _razorpay.on(Razorpay.EVENT_PAYMENT_SUCCESS, _handlePaymentSuccess);
    _razorpay.on(Razorpay.EVENT_PAYMENT_ERROR, _handlePaymentError);
    _razorpay.on(Razorpay.EVENT_EXTERNAL_WALLET, _handleExternalWallet);
  }

  final Razorpay _razorpay = Razorpay();
  PaymentSuccessHandler? _onSuccess;
  PaymentErrorHandler? _onError;

  bool get isSupported => true;

  void open({
    required String keyId,
    int? amountInMinorUnits,
    required String currency,
    String? orderId,
    String? subscriptionId,
    required String description,
    required String donorName,
    required String donorEmail,
    required String donorPhone,
    required Map<String, String> notes,
    required PaymentSuccessHandler onSuccess,
    required PaymentErrorHandler onError,
  }) {
    _onSuccess = onSuccess;
    _onError = onError;

    final options = <String, dynamic>{
      'key': keyId,
      'currency': currency,
      'name': 'HopeLedger',
      'description': description,
      'prefill': {
        'name': donorName,
        'email': donorEmail,
        'contact': donorPhone,
      },
      'notes': notes,
      'theme': {'color': '#1d4ed8'},
    };
    if (subscriptionId != null && subscriptionId.isNotEmpty) {
      options['subscription_id'] = subscriptionId;
    } else {
      options['amount'] = amountInMinorUnits;
      options['order_id'] = orderId;
    }

    try {
      _razorpay.open(options);
    } catch (error) {
      _onError?.call('Unable to open Razorpay checkout: $error');
    }
  }

  void dispose() {
    _razorpay.clear();
    _onSuccess = null;
    _onError = null;
  }

  void _handlePaymentSuccess(PaymentSuccessResponse response) {
    final callback = _onSuccess;
    if (callback == null) return;

    unawaited(
      callback(
        PaymentGatewaySuccess(
          orderId: response.orderId ?? '',
          paymentId: response.paymentId ?? '',
          signature: response.signature ?? '',
          subscriptionId:
              response.data?['razorpay_subscription_id']?.toString() ?? '',
        ),
      ),
    );
  }

  void _handlePaymentError(PaymentFailureResponse response) {
    _onError?.call(response.message ?? 'Razorpay payment failed.');
  }

  void _handleExternalWallet(ExternalWalletResponse response) {
    _onError?.call(
      'External wallet ${response.walletName ?? 'payment'} was not completed.',
    );
  }
}
