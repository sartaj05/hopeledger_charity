class DonorAnalyticsData {
  const DonorAnalyticsData({
    required this.periodDays,
    required this.periodStart,
    required this.overview,
    required this.monthlyTrend,
    required this.donationMix,
    required this.topDestinations,
    required this.givingStreak,
    required this.receiptSummary,
  });

  factory DonorAnalyticsData.fromJson(Map<String, dynamic> json) {
    return DonorAnalyticsData(
      periodDays: _int(json['period_days']),
      periodStart: DateTime.tryParse('${json['period_start'] ?? ''}'),
      overview: DonorAnalyticsOverview.fromJson(_map(json['overview'])),
      monthlyTrend: _list(
        json['monthly_trend'],
      ).map(DonorAnalyticsTrendPoint.fromJson).toList(),
      donationMix: _list(
        json['donation_mix'],
      ).map(DonorAnalyticsBreakdown.fromJson).toList(),
      topDestinations: _list(
        json['top_destinations'],
      ).map(DonorAnalyticsDestination.fromJson).toList(),
      givingStreak: DonorGivingStreak.fromJson(_map(json['giving_streak'])),
      receiptSummary: DonorReceiptSummary.fromJson(
        _map(json['receipt_summary']),
      ),
    );
  }

  final int periodDays;
  final DateTime? periodStart;
  final DonorAnalyticsOverview overview;
  final List<DonorAnalyticsTrendPoint> monthlyTrend;
  final List<DonorAnalyticsBreakdown> donationMix;
  final List<DonorAnalyticsDestination> topDestinations;
  final DonorGivingStreak givingStreak;
  final DonorReceiptSummary receiptSummary;
}

class DonorAnalyticsOverview {
  const DonorAnalyticsOverview({
    required this.successfulCount,
    required this.successfulAmount,
    required this.averageAmount,
    required this.refundedAmount,
  });

  factory DonorAnalyticsOverview.fromJson(Map<String, dynamic> json) {
    return DonorAnalyticsOverview(
      successfulCount: _int(json['successful_count']),
      successfulAmount: _number(json['successful_amount']),
      averageAmount: _number(json['average_amount']),
      refundedAmount: _number(json['refunded_amount']),
    );
  }

  final int successfulCount;
  final double successfulAmount;
  final double averageAmount;
  final double refundedAmount;
}

class DonorAnalyticsTrendPoint {
  const DonorAnalyticsTrendPoint({
    required this.month,
    required this.label,
    required this.count,
    required this.amount,
  });

  factory DonorAnalyticsTrendPoint.fromJson(Map<String, dynamic> json) {
    return DonorAnalyticsTrendPoint(
      month: DateTime.tryParse('${json['month'] ?? ''}'),
      label: _text(json['label'], fallback: 'Unknown'),
      count: _int(json['count']),
      amount: _number(json['amount']),
    );
  }

  final DateTime? month;
  final String label;
  final int count;
  final double amount;
}

class DonorAnalyticsBreakdown {
  const DonorAnalyticsBreakdown({
    required this.key,
    required this.label,
    required this.count,
    required this.amount,
  });

  factory DonorAnalyticsBreakdown.fromJson(Map<String, dynamic> json) {
    return DonorAnalyticsBreakdown(
      key: _text(json['type'], fallback: 'OTHER'),
      label: _text(json['label'], fallback: 'Other'),
      count: _int(json['count']),
      amount: _number(json['amount']),
    );
  }

  final String key;
  final String label;
  final int count;
  final double amount;
}

class DonorAnalyticsDestination {
  const DonorAnalyticsDestination({
    required this.type,
    required this.id,
    required this.name,
    required this.count,
    required this.amount,
  });

  factory DonorAnalyticsDestination.fromJson(Map<String, dynamic> json) {
    return DonorAnalyticsDestination(
      type: _text(json['type'], fallback: 'OTHER'),
      id: _nullableInt(json['id']),
      name: _text(json['name'], fallback: 'HopeLedger'),
      count: _int(json['count']),
      amount: _number(json['amount']),
    );
  }

  final String type;
  final int? id;
  final String name;
  final int count;
  final double amount;
}

class DonorGivingStreak {
  const DonorGivingStreak({
    required this.currentMonths,
    required this.bestMonths,
    required this.activeMonths,
  });

  factory DonorGivingStreak.fromJson(Map<String, dynamic> json) {
    return DonorGivingStreak(
      currentMonths: _int(json['current_months']),
      bestMonths: _int(json['best_months']),
      activeMonths: _int(json['active_months']),
    );
  }

  final int currentMonths;
  final int bestMonths;
  final int activeMonths;
}

class DonorReceiptSummary {
  const DonorReceiptSummary({
    required this.issued,
    required this.sent,
    required this.pending,
    required this.failed,
  });

  factory DonorReceiptSummary.fromJson(Map<String, dynamic> json) {
    return DonorReceiptSummary(
      issued: _int(json['issued']),
      sent: _int(json['sent']),
      pending: _int(json['pending']),
      failed: _int(json['failed']),
    );
  }

  final int issued;
  final int sent;
  final int pending;
  final int failed;
}

int _int(Object? value) => int.tryParse('$value') ?? 0;

int? _nullableInt(Object? value) {
  if (value == null || '$value' == 'null') return null;
  return int.tryParse('$value');
}

double _number(Object? value) => double.tryParse('$value') ?? 0;

String _text(Object? value, {String fallback = ''}) {
  final text = '$value';
  return value == null || text == 'null' || text.isEmpty ? fallback : text;
}

Map<String, dynamic> _map(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

List<Map<String, dynamic>> _list(Object? value) {
  if (value is! List) return const [];
  return value.map(_map).toList();
}
