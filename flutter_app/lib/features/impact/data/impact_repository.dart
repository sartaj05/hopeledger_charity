import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'impact_models.dart';

final impactRepositoryProvider = Provider<ImpactRepository>(
  (ref) => ImpactRepository(ref.watch(apiClientProvider)),
);

class ImpactRepository {
  ImpactRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<ImpactReport> loadReport({int periodDays = 365}) async {
    try {
      final response = await _apiClient.dio.get(
        '/dashboard/impact/',
        queryParameters: {'days': periodDays},
      );
      return ImpactReport.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw ImpactFailure(_messageFromDio(error));
    }
  }
}

class ImpactFailure implements Exception {
  const ImpactFailure(this.message);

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
  final message = data['message'] ?? data['detail'];
  final text = message?.toString().trim();
  return text == null || text.isEmpty
      ? 'Unable to load the public impact report. Please try again.'
      : text;
}
