class DonationReminderPreference {
  const DonationReminderPreference({
    required this.id,
    required this.enabled,
    required this.cadence,
    required this.cadenceLabel,
    required this.reminderDay,
    required this.pushEnabled,
    required this.emailEnabled,
    required this.nextReminderAt,
    required this.lastRemindedAt,
  });

  factory DonationReminderPreference.fromJson(Map<String, dynamic> json) {
    return DonationReminderPreference(
      id: _asInt(json['id']),
      enabled: _asBool(json['enabled']),
      cadence: _asString(json['cadence'], fallback: 'MONTHLY'),
      cadenceLabel: _asString(json['cadence_label'], fallback: 'Monthly'),
      reminderDay: _asInt(json['reminder_day'], fallback: 1),
      pushEnabled: _asBool(json['push_enabled']),
      emailEnabled: _asBool(json['email_enabled']),
      nextReminderAt: _asDateTime(json['next_reminder_at']),
      lastRemindedAt: _asDateTime(json['last_reminded_at']),
    );
  }

  final int id;
  final bool enabled;
  final String cadence;
  final String cadenceLabel;
  final int reminderDay;
  final bool pushEnabled;
  final bool emailEnabled;
  final DateTime? nextReminderAt;
  final DateTime? lastRemindedAt;
}

int _asInt(Object? value, {int fallback = 0}) =>
    int.tryParse('$value') ?? fallback;

String _asString(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  return '$value'.toLowerCase() == 'true';
}

DateTime? _asDateTime(Object? value) {
  final text = _asString(value);
  return DateTime.tryParse(text);
}
