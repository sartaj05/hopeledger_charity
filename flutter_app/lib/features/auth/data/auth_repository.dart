import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/storage/secure_token_storage.dart';
import 'auth_models.dart';

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return AuthRepository(
    ref.watch(apiClientProvider),
    ref.watch(secureTokenStorageProvider),
  );
});

class AuthRepository {
  AuthRepository(this._apiClient, this._tokenStorage);

  final ApiClient _apiClient;
  final SecureTokenStorage _tokenStorage;

  Future<AuthUser> login({
    required String login,
    required String password,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/accounts/login/',
        data: {'login': login.trim(), 'password': password},
      );
      final data = _map(response.data);
      final user = AuthUser.fromJson(_map(data['user']));
      final tokens = _map(data['tokens']);
      final access = '${tokens['access'] ?? ''}';
      final refresh = '${tokens['refresh'] ?? ''}';

      if (access.isEmpty || refresh.isEmpty) {
        throw const AuthFailure('Login succeeded without a valid session.');
      }

      await _tokenStorage.saveSession(
        accessToken: access,
        refreshToken: refresh,
        userJson: jsonEncode(user.toJson()),
      );
      return user;
    } on AuthFailure {
      rethrow;
    } on DioException catch (error) {
      throw AuthFailure(_messageFromDio(error));
    }
  }

  Future<AuthUser> loadProfile() async {
    try {
      final response = await _apiClient.dio.get('/accounts/profile/');
      return AuthUser.fromJson(_map(response.data));
    } on DioException catch (error) {
      throw AuthFailure(_messageFromDio(error));
    }
  }

  Future<AuthUser?> restoreSession() async {
    try {
      final access = await _tokenStorage.readAccessToken();
      final refresh = await _tokenStorage.readRefreshToken();

      if (access == null ||
          access.isEmpty ||
          refresh == null ||
          refresh.isEmpty) {
        return null;
      }

      final user = await loadProfile();
      await _tokenStorage.saveUser(jsonEncode(user.toJson()));
      return user;
    } on AuthFailure {
      await _tokenStorage.clearSession();
      return null;
    } catch (_) {
      // Plugin initialization can fail in a test host or before secure storage
      // is available. Treat that as a signed-out state for this launch.
      return null;
    }
  }

  Future<void> logout() async {
    final refresh = await _tokenStorage.readRefreshToken();

    try {
      if (refresh != null && refresh.isNotEmpty) {
        await _apiClient.dio.post(
          '/accounts/logout/',
          data: {'refresh': refresh},
        );
      }
    } on DioException {
      // The local session is cleared even when the server is unavailable.
    } finally {
      await _tokenStorage.clearSession();
    }
  }
}

class AuthFailure implements Exception {
  const AuthFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

Map<String, dynamic> _map(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

String _messageFromDio(DioException error) {
  final data = _map(error.response?.data);
  final message =
      _firstValue(data['message']) ??
      _firstValue(data['detail']) ??
      _firstValue(data['non_field_errors']);
  final status = _firstValue(data['status']);

  if (status == 'PENDING' || data['can_login'] == false) {
    final registration = _firstValue(data['charity_registration_number']);
    final suffix = registration == null ? '' : ' Registration: $registration.';
    return '${message ?? 'Charity approval is still pending.'}$suffix';
  }

  return message ?? 'Unable to connect to HopeLedger. Please try again.';
}

String? _firstValue(Object? value) {
  if (value is List && value.isNotEmpty) return _firstValue(value.first);
  if (value is Map) {
    return _firstValue(value['message']) ?? _firstValue(value['detail']);
  }
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}
