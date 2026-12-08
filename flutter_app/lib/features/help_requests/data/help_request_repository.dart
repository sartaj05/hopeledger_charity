import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../donor/data/donor_dashboard_models.dart';

final helpRequestRepositoryProvider = Provider<HelpRequestRepository>(
  (ref) => HelpRequestRepository(ref.watch(apiClientProvider)),
);

class HelpRequestRepository {
  HelpRequestRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<HelpRequestSummary>> loadMyRequests() async {
    try {
      final response = await _apiClient.dio.get('/help-requests/my/');
      return _asList(response.data).map(HelpRequestSummary.fromJson).toList();
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<void> closeRequest(int requestId) async {
    try {
      await _apiClient.dio.post('/help-requests/my/$requestId/close/');
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<HelpRequestSummary> createRequest(Map<String, dynamic> payload) async {
    try {
      final response = await _apiClient.dio.post(
        '/help-requests/my/',
        data: payload,
      );
      return HelpRequestSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }
}

class HelpRequestFailure implements Exception {
  const HelpRequestFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is List) return value.map(_asMap).toList();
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

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final detail = data['detail'] ?? data['message'];
  if (detail is List && detail.isNotEmpty) return '${detail.first}';
  if (detail != null && '$detail'.trim().isNotEmpty) return '$detail';
  return 'Unable to load your help requests. Please try again.';
}
