class AppConfig {
  const AppConfig._();

  static const appName = 'HopeLedger';
  static const rawApiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000/api/v1',
  );

  static String get apiBaseUrl {
    final base = rawApiBaseUrl.replaceFirst(RegExp(r'/+$'), '');
    return base.endsWith('/v1') ? base : '$base/v1';
  }
}
