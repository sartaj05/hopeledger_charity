import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'charity_models.dart';

final charityProfileRepositoryProvider = Provider<CharityProfileRepository>(
  (ref) => CharityProfileRepository(ref.watch(apiClientProvider)),
);

class CharityProfileRepository {
  CharityProfileRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<CharityProfile?> loadMyProfile() async {
    try {
      final response = await _apiClient.dio.get('/charities/me/');
      return CharityProfile.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      if (error.response?.statusCode == 404) return null;
      throw CharityProfileFailure(_messageFromDio(error));
    }
  }

  Future<CharityProfile> register(Map<String, dynamic> data) async {
    try {
      final response = await _apiClient.dio.post(
        '/charities/register/',
        data: data,
      );
      return CharityProfile.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityProfileFailure(_messageFromDio(error));
    }
  }

  Future<CharityProfile> update(Map<String, dynamic> data) async {
    try {
      final response = await _apiClient.dio.put('/charities/me/', data: data);
      return CharityProfile.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityProfileFailure(_messageFromDio(error));
    }
  }
}

class CharityProfileFailure implements Exception {
  const CharityProfileFailure(this.message);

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
  final message =
      _firstMessage(data['message']) ??
      _firstMessage(data['detail']) ??
      _firstMessage(data['non_field_errors']) ??
      _firstMessage(data['organization_name']) ??
      _firstMessage(data['registration_number']) ??
      _firstMessage(data['contact_email']);
  if (message != null) return message;
  if (error.response?.statusCode == 403) {
    return 'Only charity accounts can manage a charity profile.';
  }
  return 'Unable to save the charity profile. Please try again.';
}

String? _firstMessage(Object? value) {
  if (value is List && value.isNotEmpty) return _firstMessage(value.first);
  if (value is Map) {
    return _firstMessage(value['message']) ??
        _firstMessage(value['detail']) ??
        _firstMessage(value['non_field_errors']);
  }
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}
