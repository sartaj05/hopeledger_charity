import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/storage/secure_token_storage.dart';
import '../../auth/data/auth_models.dart';

final profileRepositoryProvider = Provider<ProfileRepository>((ref) {
  return ProfileRepository(
    ref.watch(apiClientProvider),
    ref.watch(secureTokenStorageProvider),
  );
});

class ProfileRepository {
  ProfileRepository(this._apiClient, this._tokenStorage);

  final ApiClient _apiClient;
  final SecureTokenStorage _tokenStorage;

  Future<AuthUser> loadProfile() async {
    try {
      final response = await _apiClient.dio.get('/accounts/profile/');
      return AuthUser.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw ProfileFailure(_messageFromDio(error));
    }
  }

  Future<AuthUser> updateProfile({
    required String username,
    required String phoneNumber,
    required String address,
  }) async {
    try {
      final response = await _apiClient.dio.patch(
        '/accounts/profile/',
        data: {
          'username': username.trim(),
          'phone_number': phoneNumber.trim(),
          'address': address.trim(),
        },
      );
      final user = AuthUser.fromJson(_asMap(response.data));
      await _tokenStorage.saveUser(jsonEncode(user.toJson()));
      return user;
    } on DioException catch (error) {
      throw ProfileFailure(_messageFromDio(error));
    }
  }

  Future<String> changePassword({
    required String currentPassword,
    required String newPassword,
    required String confirmPassword,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/accounts/password-change/',
        data: {
          'current_password': currentPassword,
          'new_password': newPassword,
          'confirm_password': confirmPassword,
        },
      );
      final data = _asMap(response.data);
      return '${data['message'] ?? 'Password changed successfully.'}';
    } on DioException catch (error) {
      throw ProfileFailure(_messageFromDio(error));
    }
  }
}

class ProfileFailure implements Exception {
  const ProfileFailure(this.message);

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
      _firstValue(data['detail']) ??
      _firstValue(data['message']) ??
      _firstValue(data['non_field_errors']);

  if (message != null) return message;

  for (final value in data.values) {
    final fieldMessage = _firstValue(value);
    if (fieldMessage != null) return fieldMessage;
  }

  return 'Unable to update your profile. Please try again.';
}

String? _firstValue(Object? value) {
  if (value is List && value.isNotEmpty) return _firstValue(value.first);
  if (value is Map) {
    return _firstValue(value['message']) ?? _firstValue(value['detail']);
  }
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}
