import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'charity_impact_dashboard_models.dart';

final charityImpactDashboardRepositoryProvider =
    Provider<CharityImpactDashboardRepository>(
      (ref) => CharityImpactDashboardRepository(ref.watch(apiClientProvider)),
    );

class CharityImpactDashboardRepository {
  CharityImpactDashboardRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<CharityImpactDashboardData> load() async {
    try {
      final response = await _apiClient.dio.get('/charities/dashboard/');
      final data = response.data is Map
          ? Map<String, dynamic>.from(response.data as Map)
          : <String, dynamic>{};
      return CharityImpactDashboardData.fromJson(
        data['impact_dashboard'] is Map
            ? Map<String, dynamic>.from(data['impact_dashboard'] as Map)
            : const <String, dynamic>{},
      );
    } on DioException catch (error) {
      throw CharityImpactDashboardFailure(
        error.response?.data is Map
            ? '${(error.response!.data as Map)['detail'] ?? (error.response!.data as Map)['message'] ?? 'Unable to load the charity impact dashboard.'}'
            : 'Unable to load the charity impact dashboard. Please try again.',
      );
    }
  }
}

class CharityImpactDashboardFailure implements Exception {
  const CharityImpactDashboardFailure(this.message);

  final String message;
}
