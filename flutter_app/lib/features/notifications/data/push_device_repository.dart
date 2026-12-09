import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';

final pushDeviceRepositoryProvider = Provider<PushDeviceRepository>(
  (ref) => PushDeviceRepository(ref.watch(apiClientProvider)),
);

class PushDeviceRepository {
  PushDeviceRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<void> register({
    required String token,
    required String platform,
    required String locale,
    String appVersion = '',
  }) async {
    try {
      await _apiClient.dio.post(
        '/notifications/devices/',
        data: {
          'token': token,
          'platform': platform,
          'locale': locale,
          'app_version': appVersion,
        },
      );
    } on DioException catch (error) {
      throw PushDeviceFailure(_messageFromDio(error));
    }
  }

  Future<void> unregister(String token) async {
    try {
      await _apiClient.dio.post(
        '/notifications/devices/unregister/',
        data: {'token': token},
      );
    } on DioException catch (error) {
      throw PushDeviceFailure(_messageFromDio(error));
    }
  }
}

class PushDeviceFailure implements Exception {
  const PushDeviceFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

String _messageFromDio(DioException error) {
  final data = error.response?.data;
  if (data is Map) {
    final detail = data['detail'] ?? data['message'];
    if (detail != null && '$detail'.trim().isNotEmpty) return '$detail';
  }
  return 'Unable to update push notification settings. Please try again.';
}
