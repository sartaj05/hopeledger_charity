import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'donor_analytics_models.dart';

final donorAnalyticsRepositoryProvider = Provider<DonorAnalyticsRepository>(
  (ref) => DonorAnalyticsRepository(ref.watch(apiClientProvider)),
);

class DonorAnalyticsRepository {
  DonorAnalyticsRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<DonorAnalyticsData> load({int periodDays = 365}) async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/my/analytics/',
        queryParameters: {'days': periodDays},
      );
      return DonorAnalyticsData.fromJson(
        response.data is Map
            ? Map<String, dynamic>.from(response.data as Map)
            : const <String, dynamic>{},
      );
    } on DioException catch (error) {
      throw DonorAnalyticsFailure(
        error.response?.data is Map
            ? '${(error.response!.data as Map)['detail'] ?? (error.response!.data as Map)['message'] ?? 'Unable to load donor analytics.'}'
            : 'Unable to load donor analytics. Please try again.',
      );
    }
  }
}

class DonorAnalyticsFailure implements Exception {
  const DonorAnalyticsFailure(this.message);

  final String message;
}
