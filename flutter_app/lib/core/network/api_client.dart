import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/app_config.dart';
import '../storage/secure_token_storage.dart';

final secureTokenStorageProvider = Provider<SecureTokenStorage>(
  (ref) => SecureTokenStorage(),
);

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(ref.watch(secureTokenStorageProvider)),
);

class ApiClient {
  ApiClient(this._tokenStorage)
    : dio = Dio(
        BaseOptions(
          baseUrl: AppConfig.apiBaseUrl,
          connectTimeout: const Duration(seconds: 15),
          receiveTimeout: const Duration(seconds: 20),
          sendTimeout: const Duration(seconds: 20),
          headers: const {'Accept': 'application/json'},
        ),
      ) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _tokenStorage.readAccessToken();
          final locale = await _tokenStorage.readLocale();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          if (locale != null && locale.isNotEmpty) {
            options.headers['Accept-Language'] = locale;
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          final shouldRefresh =
              error.response?.statusCode == 401 &&
              request.extra['skipAuthRefresh'] != true &&
              !request.path.endsWith('/accounts/token/refresh/');

          if (!shouldRefresh) {
            handler.next(error);
            return;
          }

          final tokens = await _refreshAccessToken();
          if (tokens == null) {
            await _tokenStorage.clearSession();
            handler.next(error);
            return;
          }

          request.headers['Authorization'] = 'Bearer ${tokens.accessToken}';

          try {
            final response = await dio.fetch(request);
            handler.resolve(response);
          } on DioException catch (retryError) {
            handler.next(retryError);
          }
        },
      ),
    );
  }

  final SecureTokenStorage _tokenStorage;
  final Dio dio;
  Future<_TokenPair?>? _refreshFuture;

  Future<_TokenPair?> _refreshAccessToken() {
    return _refreshFuture ??= _requestTokenRefresh().whenComplete(() {
      _refreshFuture = null;
    });
  }

  Future<_TokenPair?> _requestTokenRefresh() async {
    final refreshToken = await _tokenStorage.readRefreshToken();
    if (refreshToken == null || refreshToken.isEmpty) return null;

    try {
      final response = await dio.post(
        '/accounts/token/refresh/',
        data: {'refresh': refreshToken},
        options: Options(extra: {'skipAuthRefresh': true}),
      );
      final data = response.data;
      if (data is! Map) return null;

      final accessToken = '${data['access'] ?? ''}';
      final nextRefreshToken = '${data['refresh'] ?? refreshToken}';
      if (accessToken.isEmpty || nextRefreshToken.isEmpty) return null;

      await _tokenStorage.saveTokens(
        accessToken: accessToken,
        refreshToken: nextRefreshToken,
      );
      return _TokenPair(accessToken, nextRefreshToken);
    } on DioException {
      return null;
    }
  }
}

class _TokenPair {
  const _TokenPair(this.accessToken, this.refreshToken);

  final String accessToken;
  final String refreshToken;
}
