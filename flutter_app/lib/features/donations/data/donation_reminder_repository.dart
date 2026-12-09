import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'donation_reminder_models.dart';

final donationReminderRepositoryProvider = Provider<DonationReminderRepository>(
  (ref) => DonationReminderRepository(ref.watch(apiClientProvider)),
);

class DonationReminderRepository {
  DonationReminderRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<DonationReminderPreference> load() async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/reminder-preferences/',
      );
      return DonationReminderPreference.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw DonationReminderFailure(_messageFromDio(error));
    }
  }

  Future<DonationReminderPreference> update({
    required bool enabled,
    required String cadence,
    required int reminderDay,
    required bool pushEnabled,
    required bool emailEnabled,
  }) async {
    try {
      final response = await _apiClient.dio.patch(
        '/donations/reminder-preferences/',
        data: {
          'enabled': enabled,
          'cadence': cadence,
          'reminder_day': reminderDay,
          'push_enabled': pushEnabled,
          'email_enabled': emailEnabled,
        },
      );
      return DonationReminderPreference.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw DonationReminderFailure(_messageFromDio(error));
    }
  }
}

class DonationReminderFailure implements Exception {
  const DonationReminderFailure(this.message);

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
  final detail = data['detail'] ?? data['message'];
  if (detail is List && detail.isNotEmpty) return '${detail.first}';
  if (detail != null && '$detail'.trim().isNotEmpty) return '$detail';
  for (final value in data.values) {
    if (value is List && value.isNotEmpty) return '${value.first}';
  }
  return 'Unable to update donation reminders. Please try again.';
}
