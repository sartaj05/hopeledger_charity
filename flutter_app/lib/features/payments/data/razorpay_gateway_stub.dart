import 'dart:async';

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
  bool get isSupported => false;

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
    unawaited(
      Future<void>.value().then(
        (_) => onError(
          'Razorpay checkout is available in Android and iOS Flutter builds. '
          'Use the web client for browser checkout.',
        ),
      ),
    );
  }

  void dispose() {}
}
