import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/core/reliability/mobile_reliability.dart';

void main() {
  test('retry queue items round-trip without losing request metadata', () {
    final created = DateTime.utc(2026, 12, 10, 12, 30);
    final item = RetryQueueItem(
      id: 'device-registration-1',
      method: 'POST',
      path: '/notifications/devices/',
      payload: const {'token': 'token-1', 'platform': 'ANDROID'},
      createdAt: created,
      attempts: 2,
      nextAttemptAt: created.add(const Duration(seconds: 4)),
    );

    final restored = RetryQueueItem.fromJson(item.toJson());

    expect(restored.id, item.id);
    expect(restored.method, item.method);
    expect(restored.path, item.path);
    expect(restored.payload['token'], 'token-1');
    expect(restored.attempts, 2);
    expect(restored.nextAttemptAt, item.nextAttemptAt);
  });

  test('retry queue item defaults remain safe for malformed optional values', () {
    final restored = RetryQueueItem.fromJson({
      'id': 'draft-1',
      'path': '/notifications/devices/',
      'payload': {'token': 'token-1'},
    });

    expect(restored.method, 'POST');
    expect(restored.attempts, 0);
    expect(restored.payload['token'], 'token-1');
  });
}
