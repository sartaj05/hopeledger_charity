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

  Future<RazorpayOrder> createCampaignOrder({
    required int campaignId,
    required double amount,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/razorpay/order/',
        data: {
          'donation_type': 'CAMPAIGN',
          'campaign_id': campaignId,
          'amount': amount.toStringAsFixed(2),
          'message': message.trim(),
          'is_anonymous': isAnonymous,
          'is_public': isPublic,
        },
      );
      final order = RazorpayOrder.fromJson(_asMap(response.data));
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
