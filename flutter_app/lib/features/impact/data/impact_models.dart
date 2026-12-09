class ImpactReport {
  const ImpactReport({
    required this.periodDays,
    required this.periodStart,
    required this.periodEnd,
    required this.overview,
    required this.donationTypeBreakdown,
    required this.categoryBreakdown,
    required this.monthlyTrend,
  });

  factory ImpactReport.fromJson(Map<String, dynamic> json) {
    return ImpactReport(
      periodDays: _asInt(json['period_days']),
      periodStart: DateTime.tryParse('${json['period_start'] ?? ''}'),
      periodEnd: DateTime.tryParse('${json['period_end'] ?? ''}'),
      overview: ImpactOverview.fromJson(_asMap(json['overview'])),
      donationTypeBreakdown: _asList(
        json['donation_type_breakdown'],
      ).map(ImpactBreakdownItem.fromJson).toList(),
      categoryBreakdown: _asList(
        json['category_breakdown'],
      ).map(ImpactBreakdownItem.fromJson).toList(),
      monthlyTrend: _asList(
        json['monthly_trend'],
      ).map(ImpactTrendPoint.fromJson).toList(),
    );
  }

  final int periodDays;
  final DateTime? periodStart;
  final DateTime? periodEnd;
  final ImpactOverview overview;
  final List<ImpactBreakdownItem> donationTypeBreakdown;
  final List<ImpactBreakdownItem> categoryBreakdown;
  final List<ImpactTrendPoint> monthlyTrend;
}

class ImpactOverview {
  const ImpactOverview({
    required this.successfulDonations,
    required this.totalAmount,
    required this.donorsReached,
    required this.helpRequestsSupported,
    required this.helpRequestsFunded,
    required this.campaignsSupported,
    required this.charitiesSupported,
  });

  factory ImpactOverview.fromJson(Map<String, dynamic> json) {
    return ImpactOverview(
      successfulDonations: _asInt(json['successful_donations']),
      totalAmount: _asDouble(json['total_amount']),
      donorsReached: _asInt(json['donors_reached']),
      helpRequestsSupported: _asInt(json['help_requests_supported']),
      helpRequestsFunded: _asInt(json['help_requests_funded']),
      campaignsSupported: _asInt(json['campaigns_supported']),
      charitiesSupported: _asInt(json['charities_supported']),
    );
  }

  final int successfulDonations;
  final double totalAmount;
  final int donorsReached;
  final int helpRequestsSupported;
  final int helpRequestsFunded;
  final int campaignsSupported;
  final int charitiesSupported;
}

class ImpactBreakdownItem {
  const ImpactBreakdownItem({
    required this.label,
    required this.key,
    required this.count,
    required this.amount,
  });

  factory ImpactBreakdownItem.fromJson(Map<String, dynamic> json) {
    return ImpactBreakdownItem(
      label: _asText(json['label'], fallback: 'Other'),
      key: _asText(json['type'] ?? json['category'], fallback: 'OTHER'),
      count: _asInt(json['count']),
      amount: _asDouble(json['amount']),
    );
  }

  final String label;
  final String key;
  final int count;
  final double amount;
}

class ImpactTrendPoint {
  const ImpactTrendPoint({
    required this.month,
    required this.label,
    required this.count,
    required this.amount,
  });

  factory ImpactTrendPoint.fromJson(Map<String, dynamic> json) {
    return ImpactTrendPoint(
      month: DateTime.tryParse('${json['month'] ?? ''}'),
      label: _asText(json['label'], fallback: 'Month'),
      count: _asInt(json['count']),
      amount: _asDouble(json['amount']),
    );
  }

  final DateTime? month;
  final String label;
  final int count;
  final double amount;
}

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is List) return value.map(_asMap).toList();
  return const [];
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

String _asText(Object? value, {required String fallback}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}
