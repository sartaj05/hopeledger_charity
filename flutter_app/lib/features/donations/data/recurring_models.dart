import '../../payments/data/payment_models.dart';

class RecurringDonation {
  const RecurringDonation({
    required this.id,
    required this.donationType,
    required this.targetName,
    required this.amount,
    required this.frequency,
    required this.frequencyLabel,
    required this.status,
    required this.statusLabel,
    required this.nextChargeAt,
    required this.lastChargeAt,
    required this.authorizedAt,
    required this.successfulChargeCount,
    required this.failedChargeCount,
    required this.createdAt,
  });

  factory RecurringDonation.fromJson(Map<String, dynamic> json) {
    return RecurringDonation(
      id: _asInt(json['id']),
      donationType: _asText(json['donation_type'], fallback: 'CAMPAIGN'),
      targetName: _asText(json['target_name'], fallback: 'HopeLedger cause'),
      amount: _asDouble(json['amount']),
      frequency: _asText(json['frequency'], fallback: 'MONTHLY'),
      frequencyLabel: _asText(
        json['frequency_label'],
        fallback: _asText(json['frequency'], fallback: 'Monthly'),
      ),
      status: _asText(json['status'], fallback: 'PENDING'),
      statusLabel: _asText(
        json['status_label'],
        fallback: _asText(json['status'], fallback: 'Pending authorization'),
      ),
      nextChargeAt: _asDate(json['next_charge_at']),
      lastChargeAt: _asDate(json['last_charge_at']),
      authorizedAt: _asDate(json['authorized_at']),
      successfulChargeCount: _asInt(json['successful_charge_count']),
      failedChargeCount: _asInt(json['failed_charge_count']),
      createdAt: _asDate(json['created_at']),
    );
  }

  final int id;
  final String donationType;
  final String targetName;
  final double amount;
  final String frequency;
  final String frequencyLabel;
  final String status;
  final String statusLabel;
  final DateTime? nextChargeAt;
  final DateTime? lastChargeAt;
  final DateTime? authorizedAt;
  final int successfulChargeCount;
  final int failedChargeCount;
  final DateTime? createdAt;

  bool get isActive => status == 'ACTIVE';
  bool get isPaused => status == 'PAUSED';
  bool get isPending => status == 'PENDING';
  bool get isInactive => {'CANCELLED', 'COMPLETED'}.contains(status);
}

class RazorpaySubscription {
  const RazorpaySubscription({
    required this.recurringDonationId,
    required this.keyId,
    required this.subscriptionId,
    required this.status,
    required this.targetName,
    required this.amount,
    required this.frequencyLabel,
  });

  factory RazorpaySubscription.fromJson(Map<String, dynamic> json) {
    final subscription = _asMap(json['subscription']);
    final recurring = RecurringDonation.fromJson(
      _asMap(json['recurring_donation']),
    );
    return RazorpaySubscription(
      recurringDonationId: recurring.id,
      keyId: _asText(json['key_id']),
      subscriptionId: _asText(subscription['id']),
      status: _asText(subscription['status'], fallback: 'created'),
      targetName: recurring.targetName,
      amount: recurring.amount,
      frequencyLabel: recurring.frequencyLabel,
    );
  }

  final int recurringDonationId;
  final String keyId;
  final String subscriptionId;
  final String status;
  final String targetName;
  final double amount;
  final String frequencyLabel;

  bool get isValid =>
      recurringDonationId > 0 && keyId.isNotEmpty && subscriptionId.isNotEmpty;
}

class RecurringAuthorizationResult {
  const RecurringAuthorizationResult({
    required this.recurringDonation,
    required this.donation,
  });

  factory RecurringAuthorizationResult.fromJson(Map<String, dynamic> json) {
    return RecurringAuthorizationResult(
      recurringDonation: RecurringDonation.fromJson(
        _asMap(json['recurring_donation']),
      ),
      donation: DonationPaymentReceipt.fromJson(json),
    );
  }

  final RecurringDonation recurringDonation;
  final DonationPaymentReceipt donation;
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

DateTime? _asDate(Object? value) => DateTime.tryParse('$value');

String _asText(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}
