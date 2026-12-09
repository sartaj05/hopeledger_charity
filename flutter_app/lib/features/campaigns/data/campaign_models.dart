class CampaignSummary {
  const CampaignSummary({
    required this.id,
    required this.charityName,
    required this.title,
    required this.description,
    required this.goalAmount,
    required this.collectedAmount,
    required this.progressPercentage,
    required this.startDate,
    required this.endDate,
    required this.image,
    required this.status,
    required this.isPublic,
    required this.createdAt,
    this.updatedAt,
    this.isActiveFromApi,
  });

  factory CampaignSummary.fromJson(Map<String, dynamic> json) {
    return CampaignSummary(
      id: _asInt(json['id']),
      charityName: _asString(json['charity_name']),
      title: _asString(json['title']),
      description: _asString(json['description']),
      goalAmount: _asDouble(json['goal_amount']),
      collectedAmount: _asDouble(
        json['collected_amount'] ?? json['received_amount'],
      ),
      progressPercentage: _asDouble(json['progress_percentage']),
      startDate: _asDate(json['start_date']),
      endDate: _asDate(json['end_date']),
      image: _nullableString(json['image']),
      status: _asString(json['status'], fallback: 'ACTIVE'),
      isPublic: _asBool(json['is_public']),
      createdAt: _asDateTime(json['created_at']),
      updatedAt: _asDateTime(json['updated_at']),
      isActiveFromApi: json['is_active'] == null
          ? null
          : _asBool(json['is_active']),
    );
  }

  final int id;
  final String charityName;
  final String title;
  final String description;
  final double goalAmount;
  final double collectedAmount;
  final double progressPercentage;
  final DateTime? startDate;
  final DateTime? endDate;
  final String? image;
  final String status;
  final bool isPublic;
  final DateTime? createdAt;
  final DateTime? updatedAt;
  final bool? isActiveFromApi;

  double get remainingAmount =>
      (goalAmount - collectedAmount).clamp(0, double.infinity).toDouble();

  int get progressPercent => progressPercentage.round().clamp(0, 100).toInt();

  bool get isActive => isActiveFromApi ?? (status == 'ACTIVE' && isPublic);

  bool get canEdit => status == 'PENDING' || status == 'REJECTED';

  String get displayCharityName =>
      charityName.isEmpty ? 'Verified charity' : charityName;
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

String _asString(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

String? _nullableString(Object? value) {
  final text = _asString(value);
  return text.isEmpty ? null : text;
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  return '$value'.toLowerCase() == 'true';
}

DateTime? _asDate(Object? value) {
  final text = _asString(value);
  if (text.isEmpty) return null;
  return DateTime.tryParse(text);
}

DateTime? _asDateTime(Object? value) => _asDate(value);
