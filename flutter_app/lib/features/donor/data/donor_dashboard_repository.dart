import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'donor_dashboard_models.dart';

final donorDashboardRepositoryProvider = Provider<DonorDashboardRepository>(
  (ref) => DonorDashboardRepository(ref.watch(apiClientProvider)),
);

class DonorDashboardRepository {
  DonorDashboardRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<DonorDashboardData> load() async {
    final responses = await Future.wait<Response<dynamic>>([
      _apiClient.dio.get('/help-requests/my/'),
      _apiClient.dio.get('/donations/my/'),
      _apiClient.dio.get('/notifications/', queryParameters: {'limit': 4}),
    ]);

    return DonorDashboardData(
      helpRequests: _asList(
        responses[0].data,
      ).map(HelpRequestSummary.fromJson).toList(),
      donations: _asList(
        responses[1].data,
      ).map(DonationSummary.fromJson).toList(),
      notifications: _asList(
        responses[2].data,
      ).map(NotificationSummary.fromJson).toList(),
    );
  }
}

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is List) {
    return value.map(_asMap).toList();
  }

  if (value is Map) {
    final results = value['results'];
    if (results is List) return results.map(_asMap).toList();
  }

  return const [];
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}
