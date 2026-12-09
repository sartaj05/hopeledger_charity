class PublicLedgerEntry {
  const PublicLedgerEntry({
    required this.id,
    required this.transactionId,
    required this.donorDisplayName,
    required this.receiverDisplayName,
    required this.donationType,
    required this.amount,
    required this.donatedAt,
    required this.isPublic,
    required this.createdAt,
  });

  factory PublicLedgerEntry.fromJson(Map<String, dynamic> json) {
    return PublicLedgerEntry(
      id: _asInt(json['id']),
      transactionId: _asString(
        json['transaction_id'],
        fallback: 'Unknown transaction',
      ),
      donorDisplayName: _asString(
        json['donor_display_name'],
        fallback: 'Anonymous Donor',
      ),
      receiverDisplayName: _asString(
        json['receiver_display_name'],
        fallback: 'HopeLedger receiver',
      ),
      donationType: _asString(json['donation_type'], fallback: 'DONATION'),
      amount: _asDouble(json['amount']),
      donatedAt: _asDateTime(json['donated_at']),
      isPublic: _asBool(json['is_public']),
      createdAt: _asDateTime(json['created_at']),
    );
  }

  final int id;
  final String transactionId;
  final String donorDisplayName;
  final String receiverDisplayName;
  final String donationType;
  final double amount;
  final DateTime? donatedAt;
  final bool isPublic;
  final DateTime? createdAt;

  String get donationTypeLabel {
    switch (donationType) {
      case 'HELP_REQUEST':
        return 'Help request';
      case 'CAMPAIGN':
        return 'Campaign';
      case 'CHARITY':
        return 'Charity';
      default:
        return donationType;
    }
  }
}

class PublicLedgerPageData {
  const PublicLedgerPageData({
    required this.entries,
    required this.totalCount,
    required this.hasNext,
    required this.hasPrevious,
  });

  final List<PublicLedgerEntry> entries;
  final int totalCount;
  final bool hasNext;
  final bool hasPrevious;
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

String _asString(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

DateTime? _asDateTime(Object? value) {
  final text = _asString(value);
  return text.isEmpty ? null : DateTime.tryParse(text);
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  return '$value'.toLowerCase() == 'true';
}
