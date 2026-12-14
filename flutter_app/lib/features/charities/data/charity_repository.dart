import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'charity_models.dart';

final charityRepositoryProvider = Provider<CharityRepository>(
  (ref) => CharityRepository(ref.watch(apiClientProvider)),
);

class CharityRepository {
  CharityRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<CharityPageData> loadCharityPage({
    int page = 1,
    String search = '',
    String state = '',
    String ordering = 'newest',
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/',
        queryParameters: {
          'page': page,
          'page_size': 10,
          if (search.trim().isNotEmpty) 'search': search.trim(),
          if (state.trim().isNotEmpty) 'state': state.trim(),
          if (ordering.trim().isNotEmpty) 'ordering': ordering.trim(),
        },
      );
      return CharityPageData.fromJson(response.data);
    } on DioException catch (error) {
      throw CharityFailure(_messageFromDio(error));
    }
  }

  Future<List<CharitySummary>> loadCharities() async {
    final page = await loadCharityPage();
    return page.charities.where((charity) => !charity.isBlocked).toList();
  }

  Future<CharitySummary> loadCharity(int charityId) async {
    try {
      final response = await _apiClient.dio.get('/charities/$charityId/');
      return CharitySummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityFailure(_messageFromDio(error));
    }
  }

  Future<List<SavedCharity>> loadSavedCharities() async {
    try {
      final response = await _apiClient.dio.get('/charities/saved/');
      return _asList(response.data).map(SavedCharity.fromJson).toList();
    } on DioException catch (error) {
      throw CharityFailure(_messageFromDio(error));
    }
  }

  Future<SavedCharity> saveCharity(
    int charityId, {
    bool isFavorite = true,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/charities/saved/',
        data: {'charity_id': charityId, 'is_favorite': isFavorite},
      );
      return SavedCharity.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityFailure(_messageFromDio(error));
    }
  }

  Future<SavedCharity> setFavorite(
    int charityId, {
    required bool isFavorite,
  }) async {
    try {
      final response = await _apiClient.dio.patch(
        '/charities/saved/$charityId/',
        data: {'is_favorite': isFavorite},
      );
      return SavedCharity.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityFailure(_messageFromDio(error));
    }
  }

  Future<void> unsaveCharity(int charityId) async {
    try {
      await _apiClient.dio.delete('/charities/saved/$charityId/');
    } on DioException catch (error) {
      throw CharityFailure(_messageFromDio(error));
    }
  }
}

class CharityFailure implements Exception {
  const CharityFailure(this.message);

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
  if (error.response?.statusCode == 404) {
    return 'This charity profile is no longer available.';
  }
  return 'Unable to load approved charities. Please try again.';
}
