import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/donations/data/donation_reminder_models.dart';

void main() {
  test('maps donation reminder preference and scheduled channels', () {
    final preference = DonationReminderPreference.fromJson({
      'id': 7,
      'enabled': true,
      'cadence': 'QUARTERLY',
      'cadence_label': 'Quarterly',
      'reminder_day': 15,
      'push_enabled': false,
      'email_enabled': true,
      'next_reminder_at': '2027-03-15T09:00:00+05:30',
      'last_reminded_at': null,
    });

    expect(preference.id, 7);
    expect(preference.enabled, isTrue);
    expect(preference.cadence, 'QUARTERLY');
    expect(preference.reminderDay, 15);
    expect(preference.pushEnabled, isFalse);
    expect(preference.emailEnabled, isTrue);
    expect(preference.nextReminderAt, isNotNull);
    expect(preference.lastRemindedAt, isNull);
  });
}
