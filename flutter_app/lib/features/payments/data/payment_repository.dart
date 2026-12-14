import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'payment_gateway.dart';
import 'payment_models.dart';

final paymentRepositoryProvider = Provider<PaymentRepository>(
  (ref) => PaymentRepository(ref.watch(apiClientProvider)),
);

class PaymentRepository {
  PaymentRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<PaymentCapabilities> loadCapabilities() async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/payment-capabilities/',
      );
      return PaymentCapabilities.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw PaymentFailure(_messageFromDio(error));
    }
  }

  Future<RazorpayOrder> createCampaignOrder({
    required int campaignId,
    required double amount,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
    String donorCountryCode = 'IN',
    String fcraDeclaration = '',
    String? idempotencyKey,
  }) async {
    return createOrder(
      donationType: 'CAMPAIGN',
      targetId: campaignId,
      amount: amount,
      message: message,
      isAnonymous: isAnonymous,
      isPublic: isPublic,
      donorCountryCode: donorCountryCode,
      fcraDeclaration: fcraDeclaration,
      idempotencyKey: idempotencyKey,
    );
  }

  Future<RazorpayOrder> createCharityOrder({
    required int charityId,
    required double amount,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
    String donorCountryCode = 'IN',
    String fcraDeclaration = '',
    String? idempotencyKey,
  }) async {
    return createOrder(
      donationType: 'CHARITY',
      targetId: charityId,
      amount: amount,
      message: message,
      isAnonymous: isAnonymous,
      isPublic: isPublic,
      donorCountryCode: donorCountryCode,
      fcraDeclaration: fcraDeclaration,
      idempotencyKey: idempotencyKey,
    );
  }

  Future<RazorpayOrder> createHelpRequestOrder({
    required int helpRequestId,
    required double amount,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
    String donorCountryCode = 'IN',
    String fcraDeclaration = '',
    String? idempotencyKey,
  }) async {
    return createOrder(
      donationType: 'HELP_REQUEST',
      targetId: helpRequestId,
      amount: amount,
      message: message,
      isAnonymous: isAnonymous,
      isPublic: isPublic,
      donorCountryCode: donorCountryCode,
      fcraDeclaration: fcraDeclaration,
      idempotencyKey: idempotencyKey,
    );
  }

  Future<RazorpayOrder> createOrder({
    required String donationType,
    required int targetId,
    required double amount,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
    String donorCountryCode = 'IN',
    String fcraDeclaration = '',
    String? idempotencyKey,
  }) async {
    try {
      final targetField = switch (donationType) {
        'CHARITY' => 'charity_id',
        'CAMPAIGN' => 'campaign_id',
        'HELP_REQUEST' => 'help_request_id',
        _ => throw const PaymentFailure('Unsupported donation type.'),
      };
      final response = await _apiClient.dio.post(
        '/donations/razorpay/order/',
        data: {
          'donation_type': donationType,
          targetField: targetId,
          'amount': amount.toStringAsFixed(2),
          'message': message.trim(),
          'is_anonymous': isAnonymous,
          'is_public': isPublic,
          'donor_country_code': donorCountryCode,
          'fcra_declaration': fcraDeclaration.trim(),
        },
        options: idempotencyKey == null
            ? null
            : Options(headers: {'Idempotency-Key': idempotencyKey}),
      );
      final data = _asMap(response.data);
      if (data['fcra_verification_required'] == true) {
        throw PaymentFailure(
          '${data['message'] ?? 'Foreign-source donation is pending FCRA review.'}',
        );
      }
      final order = RazorpayOrder.fromJson(data);
      if (!order.isValid) {
        throw const PaymentFailure(
          'The payment order was incomplete. Please try again.',
        );
      }
      return order;
    } on DioException catch (error) {
      throw PaymentFailure(_messageFromDio(error));
    }
  }

  Future<DonationPaymentReceipt> createMockDonation({
    required String donationType,
    required int targetId,
    required double amount,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
    String donorCountryCode = 'IN',
    String fcraDeclaration = '',
  }) async {
    try {
      final targetField = switch (donationType) {
        'CHARITY' => 'charity_id',
        'HELP_REQUEST' => 'help_request_id',
        'CAMPAIGN' => 'campaign_id',
        _ => throw const PaymentFailure('Unsupported donation type.'),
      };
      final response = await _apiClient.dio.post(
        '/donations/create/',
        data: {
          'donation_type': donationType,
          targetField: targetId,
          'amount': amount.toStringAsFixed(2),
          'message': message.trim(),
          'is_anonymous': isAnonymous,
          'is_public': isPublic,
          'donor_country_code': donorCountryCode,
          'fcra_declaration': fcraDeclaration.trim(),
        },
      );
      final data = _asMap(response.data);
      if (data['fcra_verification_required'] == true) {
        throw PaymentFailure(
          '${data['message'] ?? 'Foreign-source donation is pending FCRA review.'}',
        );
      }
      return DonationPaymentReceipt.fromJson(data);
    } on DioException catch (error) {
      throw PaymentFailure(_messageFromDio(error));
    }
  }

  Future<DonationPaymentReceipt> verifyPayment({
    required int donationId,
    required PaymentGatewaySuccess payment,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/razorpay/verify/',
        data: {
          'donation_id': donationId,
          'razorpay_order_id': payment.orderId,
          'razorpay_payment_id': payment.paymentId,
          'razorpay_signature': payment.signature,
        },
      );
      return DonationPaymentReceipt.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw PaymentFailure(_messageFromDio(error));
    }
  }

  Future<RazorpayOrder> retryPayment({required int donationId}) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/my/$donationId/payment/retry/',
      );
      final order = RazorpayOrder.fromJson(_asMap(response.data));
      if (!order.isValid) {
        throw const PaymentFailure(
          'The recovery order was incomplete. Please try again.',
        );
      }
      return order;
    } on DioException catch (error) {
      throw PaymentFailure(_messageFromDio(error));
    }
  }

  Future<DonationPaymentReceipt> reconcilePayment({
    required int donationId,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/my/$donationId/payment/reconcile/',
      );
      return DonationPaymentReceipt.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw PaymentFailure(_messageFromDio(error));
    }
  }
}

class PaymentCapabilities {
  const PaymentCapabilities({
    required this.mode,
    required this.liveEnabled,
    required this.mockEnabled,
    required this.supportedOneTimeTypes,
    required this.recurringEnabled,
    required this.message,
  });

  factory PaymentCapabilities.fromJson(Map<String, dynamic> json) {
    return PaymentCapabilities(
      mode: '${json['mode'] ?? 'DEMO_ONLY'}',
      liveEnabled: json['live_enabled'] == true,
      mockEnabled: json['mock_enabled'] == true,
      supportedOneTimeTypes:
          (json['supported_one_time_types'] is List
                  ? json['supported_one_time_types'] as List
                  : const <dynamic>[])
              .map((value) => '$value')
              .toSet(),
      recurringEnabled: json['recurring_enabled'] == true,
      message: '${json['message'] ?? 'Payments are unavailable.'}',
    );
  }

  static const safeDefault = PaymentCapabilities(
    mode: 'DEMO_ONLY',
    liveEnabled: false,
    mockEnabled: false,
    supportedOneTimeTypes: <String>{},
    recurringEnabled: false,
    message: 'Payments are unavailable until the deployment is configured.',
  );

  final String mode;
  final bool liveEnabled;
  final bool mockEnabled;
  final Set<String> supportedOneTimeTypes;
  final bool recurringEnabled;
  final String message;

  bool supports(String donationType) =>
      supportedOneTimeTypes.contains(donationType);

  bool canUseMock(String donationType) => mockEnabled;

  bool allows(String donationType) =>
      supports(donationType) || canUseMock(donationType);
}

class PaymentFailure implements Exception {
  const PaymentFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final message =
      _firstMessage(data['message']) ??
      _firstMessage(data['detail']) ??
      _firstMessage(data['non_field_errors']) ??
      _firstMessage(data['amount']) ??
      _firstMessage(data['campaign_id']);

  if (message != null) return message;
  if (error.response?.statusCode == 401) {
    return 'Your session has expired. Please sign in again.';
  }
  if (error.response?.statusCode == 502) {
    return 'Razorpay could not start this payment. Please try again.';
  }
  if (error.response?.statusCode == 409) {
    return 'This payment is already being reconciled. Check its status first.';
  }
  return 'Unable to start or verify this payment. Please try again.';
}

String? _firstMessage(Object? value) {
  if (value is List && value.isNotEmpty) return _firstMessage(value.first);
  if (value is Map) {
    return _firstMessage(value['message']) ??
        _firstMessage(value['detail']) ??
        _firstMessage(value['non_field_errors']);
  }
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}
