class CharitySummary {
  const CharitySummary({
    required this.id,
    required this.organizationName,
    required this.registrationNumber,
    required this.city,
    required this.state,
    required this.mission,
    required this.website,
    required this.logo,
    required this.verificationStatus,
    required this.isVerified,
    required this.isBlocked,
    required this.totalReceivedAmount,
    required this.createdAt,
  });

  factory CharitySummary.fromJson(Map<String, dynamic> json) {
    return CharitySummary(
      id: _asInt(json['id']),
      organizationName: _asString(json['organization_name']),
      registrationNumber: _asString(json['registration_number']),
      city: _asString(json['city']),
      state: _asString(json['state']),
      mission: _asString(json['mission']),
      website: _asString(json['website']),
      logo: _nullableString(json['logo']),
      verificationStatus: _asString(json['verification_status']),
      isVerified: _asBool(json['is_verified']),
      isBlocked: _asBool(json['is_blocked']),
      totalReceivedAmount: _asDouble(json['total_received_amount']),
      createdAt: _asDateTime(json['created_at']),
    );
  }

  final int id;
  final String organizationName;
  final String registrationNumber;
  final String city;
  final String state;
  final String mission;
  final String website;
  final String? logo;
  final String verificationStatus;
  final bool isVerified;
  final bool isBlocked;
  final double totalReceivedAmount;
  final DateTime? createdAt;

  String get locationLabel {
    final parts = [city, state].where((value) => value.trim().isNotEmpty);
    return parts.isEmpty ? 'Location not provided' : parts.join(', ');
  }

  String get initials {
    final words = organizationName
        .trim()
        .split(RegExp(r'\s+'))
        .where((word) => word.isNotEmpty)
        .toList();
    if (words.isEmpty) return 'HL';
    if (words.length == 1) {
      final length = words.first.length >= 2 ? 2 : 1;
      return words.first.substring(0, length).toUpperCase();
    }
    return '${words.first[0]}${words[1][0]}'.toUpperCase();
  }
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

String _asString(Object? value) {
  if (value == null) return '';
  return '$value'.trim();
}

String? _nullableString(Object? value) {
  final text = _asString(value);
  return text.isEmpty || text == 'null' ? null : text;
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  return '$value'.toLowerCase() == 'true';
}

DateTime? _asDateTime(Object? value) {
  final text = _asString(value);
  return DateTime.tryParse(text);
}
