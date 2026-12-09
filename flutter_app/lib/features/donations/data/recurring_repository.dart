import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../payments/data/payment_gateway.dart';
import 'recurring_models.dart';

final recurringDonationRepositoryProvider =
    Provider<RecurringDonationRepository>(
      (ref) => RecurringDonationRepository(ref.watch(apiClientProvider)),
    );

class RecurringDonationRepository {
  RecurringDonationRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<RecurringDonation>> loadDonations() async {
    try {
      final response = await _apiClient.dio.get('/donations/recurring/');
      final data = _asMap(response.data);
      return _asList(data['results']).map(RecurringDonation.fromJson).toList();
    } on DioException catch (error) {
      throw RecurringDonationFailure(_messageFromDio(error));
    }
  }

  Future<RazorpaySubscription> createCampaignSubscription({
    required int campaignId,
    required double amount,
    required String frequency,
    required String message,
    required bool isAnonymous,
    required bool isPublic,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/recurring/',
        data: {
          'donation_type': 'CAMPAIGN',
          'campaign_id': campaignId,
          'amount': amount.toStringAsFixed(2),
          'frequency': frequency,
          'message': message.trim(),
          'is_anonymous': isAnonymous,
          'is_public': isPublic,
        },
      );
      final subscription = RazorpaySubscription.fromJson(_asMap(response.data));
      if (!subscription.isValid) {
        throw const RecurringDonationFailure(
          'The recurring authorization was incomplete. Please try again.',
        );
      }
      return subscription;
    } on DioException catch (error) {
      throw RecurringDonationFailure(_messageFromDio(error));
    }
  }

  Future<RecurringAuthorizationResult> verifyAuthorization({
    required int recurringDonationId,
    required PaymentGatewaySuccess payment,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/recurring/verify/',
        data: {
          'recurring_donation_id': recurringDonationId,
          'razorpay_subscription_id': payment.subscriptionId,
          'razorpay_payment_id': payment.paymentId,
          'razorpay_signature': payment.signature,
        },
      );
      return RecurringAuthorizationResult.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw RecurringDonationFailure(_messageFromDio(error));
    }
  }

  Future<RecurringDonation> pause(int id) => _changeStatus(id, 'pause');

  Future<RecurringDonation> resume(int id) => _changeStatus(id, 'resume');

  Future<RecurringDonation> cancel(int id) => _changeStatus(id, 'cancel');

  Future<RecurringDonation> _changeStatus(int id, String action) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/recurring/$id/$action/',
      );
      return RecurringDonation.fromJson(
        _asMap(response.data)['recurring_donation'],
      );
    } on DioException catch (error) {
      throw RecurringDonationFailure(_messageFromDio(error));
    }
  }
}

class RecurringDonationFailure implements Exception {
  const RecurringDonationFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is List) return value.map(_asMap).toList();
  return const [];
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
  final message = data['message'] ?? data['detail'];
  final text = message?.toString().trim();
  if (text != null && text.isNotEmpty) return text;
  if (error.response?.statusCode == 401) {
    return 'Your session has expired. Please sign in again.';
  }
  if (error.response?.statusCode == 502) {
    return 'Razorpay could not start recurring authorization. Please try again.';
  }
  return 'Unable to update recurring donations. Please try again.';
}
