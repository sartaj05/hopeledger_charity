import 'dart:async';
import 'dart:convert';
import 'dart:ui' as ui;

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../network/api_client.dart';
import '../storage/secure_token_storage.dart';

final mobileDraftStoreProvider = Provider<MobileDraftStore>(
  (ref) => MobileDraftStore(ref.watch(secureTokenStorageProvider)),
);

final mobileRetryQueueProvider = Provider<MobileRetryQueue>(
  (ref) => MobileRetryQueue(ref.watch(secureTokenStorageProvider)),
);

class MobileDraftStore {
  MobileDraftStore(this._storage);

  final SecureTokenStorage _storage;

  Future<void> save(String name, Map<String, dynamic> draft) async {
    await _storage.writeValue(
      'hopeledger_draft_$name',
      jsonEncode({...draft, 'saved_at': DateTime.now().toIso8601String()}),
    );
  }

  Future<Map<String, dynamic>?> read(String name) async {
    final raw = await _storage.readValue('hopeledger_draft_$name');
    if (raw == null || raw.isEmpty) return null;
    try {
      final decoded = jsonDecode(raw);
      return decoded is Map
          ? decoded.map((key, value) => MapEntry('$key', value))
          : null;
    } on FormatException {
      await clear(name);
      return null;
    }
  }

  Future<void> clear(String name) =>
      _storage.deleteValue('hopeledger_draft_$name');
}

class RetryQueueItem {
  const RetryQueueItem({
    required this.id,
    required this.method,
    required this.path,
    required this.payload,
    required this.createdAt,
    this.attempts = 0,
    this.nextAttemptAt,
  });

  factory RetryQueueItem.fromJson(Map<String, dynamic> json) {
    return RetryQueueItem(
      id: '${json['id'] ?? ''}',
      method: '${json['method'] ?? 'POST'}',
      path: '${json['path'] ?? ''}',
      payload: _map(json['payload']),
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}') ??
          DateTime.fromMillisecondsSinceEpoch(0),
      attempts: int.tryParse('${json['attempts'] ?? 0}') ?? 0,
      nextAttemptAt: DateTime.tryParse('${json['next_attempt_at'] ?? ''}'),
    );
  }

  final String id;
  final String method;
  final String path;
  final Map<String, dynamic> payload;
  final DateTime createdAt;
  final int attempts;
  final DateTime? nextAttemptAt;

  RetryQueueItem copyWith({int? attempts, DateTime? nextAttemptAt}) {
    return RetryQueueItem(
      id: id,
      method: method,
      path: path,
      payload: payload,
      createdAt: createdAt,
      attempts: attempts ?? this.attempts,
      nextAttemptAt: nextAttemptAt ?? this.nextAttemptAt,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'method': method,
        'path': path,
        'payload': payload,
        'created_at': createdAt.toIso8601String(),
        'attempts': attempts,
        'next_attempt_at': nextAttemptAt?.toIso8601String(),
      };
}

class MobileRetryQueue {
  MobileRetryQueue(this._storage);

  static const _storageKey = 'hopeledger_mobile_retry_queue';
  static const maxItems = 25;
  static const maxAttempts = 6;

  final SecureTokenStorage _storage;

  Future<List<RetryQueueItem>> pending() async {
    final raw = await _storage.readValue(_storageKey);
    if (raw == null || raw.isEmpty) return const [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      return decoded
          .whereType<Map>()
          .map((item) => RetryQueueItem.fromJson(_map(item)))
          .where((item) => item.path.isNotEmpty && item.id.isNotEmpty)
          .toList();
    } on FormatException {
      await _save(const []);
      return const [];
    }
  }

  Future<void> enqueue({
    required String path,
    required Map<String, dynamic> payload,
    String method = 'POST',
  }) async {
    final items = await pending();
    final duplicate = items.any(
      (item) => item.path == path && jsonEncode(item.payload) == jsonEncode(payload),
    );
    if (duplicate) return;
    final item = RetryQueueItem(
      id: '${DateTime.now().microsecondsSinceEpoch}',
      method: method,
      path: path,
      payload: payload,
      createdAt: DateTime.now(),
    );
    await _save([...items, item].take(maxItems).toList());
  }

  Future<int> flush(Dio dio) async {
    final items = await pending();
    if (items.isEmpty) return 0;
    final remaining = <RetryQueueItem>[];
    var completed = 0;
    final now = DateTime.now();
    for (final item in items) {
      if (item.nextAttemptAt != null && item.nextAttemptAt!.isAfter(now)) {
        remaining.add(item);
        continue;
      }
      try {
        await dio.request<void>(
          item.path,
          data: item.payload,
          options: Options(
            method: item.method,
            headers: {'X-Client-Request-ID': item.id},
          ),
        );
        completed++;
      } on DioException catch (error) {
        final status = error.response?.statusCode ?? 0;
        final permanent = status >= 400 && status < 500 && status != 408 && status != 429;
        if (permanent || item.attempts >= maxAttempts) continue;
        final exponent = item.attempts.clamp(0, 5).toInt();
        final nextAttempt = now.add(Duration(seconds: 1 << exponent));
        remaining.add(
          item.copyWith(
            attempts: item.attempts + 1,
            nextAttemptAt: nextAttempt,
          ),
        );
      }
    }
    await _save(remaining);
    return completed;
  }

  Future<void> _save(List<RetryQueueItem> items) => _storage.writeValue(
        _storageKey,
        jsonEncode(items.map((item) => item.toJson()).toList()),
      );
}

class MobileCrashReporter {
  MobileCrashReporter({SecureTokenStorage? storage})
    : _storage = storage ?? SecureTokenStorage();

  static const _storageKey = 'hopeledger_mobile_error_events';
  final SecureTokenStorage _storage;

  void install() {
    final previousFlutterHandler = FlutterError.onError;
    FlutterError.onError = (details) {
      previousFlutterHandler?.call(details);
      unawaited(record(details.exception, details.stack ?? StackTrace.current, source: 'flutter'));
    };

    final previousPlatformHandler = ui.PlatformDispatcher.instance.onError;
    ui.PlatformDispatcher.instance.onError = (error, stack) {
      unawaited(record(error, stack, source: 'platform'));
      return previousPlatformHandler?.call(error, stack) ?? true;
    };
  }

  Future<void> record(Object error, StackTrace stack, {String source = 'app'}) async {
    try {
      final event = {
        'source': source,
        'error': '$error',
        'stack': '$stack',
        'created_at': DateTime.now().toIso8601String(),
      };
      final current = await _readEvents();
      await _storage.writeValue(
        _storageKey,
        jsonEncode([...current, event].take(20).toList()),
      );
    } catch (storageError) {
      debugPrint('HopeLedger mobile error buffer unavailable: $storageError');
    }
    debugPrint('HopeLedger mobile error [$source]: $error');
  }

  Future<List<Map<String, dynamic>>> _readEvents() async {
    final raw = await _storage.readValue(_storageKey);
    if (raw == null || raw.isEmpty) return const [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      return decoded.whereType<Map>().map(_map).toList();
    } on FormatException {
      return const [];
    }
  }
}

Map<String, dynamic> _map(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) return value.map((key, item) => MapEntry('$key', item));
  return <String, dynamic>{};
}
