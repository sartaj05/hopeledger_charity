import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/donor/data/donor_dashboard_models.dart';

void main() {
  test('maps notification center response fields', () {
    final notification = NotificationSummary.fromJson({
      'id': 9,
      'title': 'Request verified',
      'message': 'Your request is now public.',
      'notification_type': 'HELP_REQUEST_VERIFIED',
      'target_model': 'HelpRequest',
      'target_id': 42,
      'target_url': '/user/help-requests/42/',
      'is_read': false,
      'created_at': '2026-12-08T10:00:00Z',
    });

    expect(notification.id, 9);
    expect(notification.notificationType, 'HELP_REQUEST_VERIFIED');
    expect(notification.targetModel, 'HelpRequest');
    expect(notification.targetId, 42);
    expect(notification.targetUrl, '/user/help-requests/42/');
    expect(notification.isRead, isFalse);
  });
}
