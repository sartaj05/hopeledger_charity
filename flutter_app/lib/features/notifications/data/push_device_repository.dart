import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/reliability/mobile_reliability.dart';

final pushDeviceRepositoryProvider = Provider<PushDeviceRepository>(
  (ref) => PushDeviceRepository(
    ref.watch(apiClientProvider),
    ref.watch(mobileRetryQueueProvider),
  ),
);

class PushDeviceRepository {
  PushDeviceRepository(this._apiClient, this._retryQueue);

  final ApiClient _apiClient;
  final MobileRetryQueue _retryQueue;

  Future<void> register({
    required String token,
    required String platform,
    required String locale,
    String appVersion = '',
  }) async {
    try {
      await _retryQueue.flush(_apiClient.dio);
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
      if (_isRetryable(error)) {
        await _retryQueue.enqueue(
          path: '/notifications/devices/',
          payload: {
            'token': token,
            'platform': platform,
            'locale': locale,
            'app_version': appVersion,
          },
        );
      }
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

bool _isRetryable(DioException error) {
  final status = error.response?.statusCode;
  return status == null || status == 408 || status == 429 || status >= 500;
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
