class CharityPayoutReport {
  const CharityPayoutReport({
    required this.charity,
    required this.feePercent,
    required this.summary,
    required this.results,
  });

  factory CharityPayoutReport.fromJson(Map<String, dynamic> json) {
    return CharityPayoutReport(
      charity: CharitySettlementProfile.fromJson(_asMap(json['charity'])),
      feePercent: _asDouble(json['fee_percent']),
      summary: CharitySettlementSummary.fromJson(_asMap(json['summary'])),
      results: _asList(json['results']).map(CharityPayoutRow.fromJson).toList(),
    );
  }

  final CharitySettlementProfile charity;
  final double feePercent;
  final CharitySettlementSummary summary;
  final List<CharityPayoutRow> results;
}

class CharitySettlementProfile {
  const CharitySettlementProfile({
    required this.id,
    required this.name,
    required this.merchantAccountId,
    required this.merchantStatus,
  });

  factory CharitySettlementProfile.fromJson(Map<String, dynamic> json) {
    return CharitySettlementProfile(
      id: _asInt(json['id']),
      name: _asString(json['name'], fallback: 'Charity'),
      merchantAccountId: _nullableString(json['merchant_account_id']),
      merchantStatus: _asString(
        json['merchant_status'],
        fallback: 'NOT_CONFIGURED',
      ),
    );
  }

  final int id;
  final String name;
  final String? merchantAccountId;
  final String merchantStatus;

  bool get isOnboarded =>
      merchantAccountId != null && merchantStatus == 'ACTIVE';
}

class CharitySettlementSummary {
  const CharitySettlementSummary({
    required this.records,
    required this.grossAmount,
    required this.fees,
    required this.refunds,
    required this.settledAmount,
    required this.pendingAmount,
  });

  factory CharitySettlementSummary.fromJson(Map<String, dynamic> json) {
    return CharitySettlementSummary(
      records: _asInt(json['records']),
      grossAmount: _asDouble(json['gross_amount']),
      fees: _asDouble(json['fees']),
      refunds: _asDouble(json['refunds']),
      settledAmount: _asDouble(json['settled_amount']),
      pendingAmount: _asDouble(json['pending_amount']),
    );
  }

  final int records;
  final double grossAmount;
  final double fees;
  final double refunds;
  final double settledAmount;
  final double pendingAmount;
}

class CharityPayoutRow {
  const CharityPayoutRow({
    required this.donationId,
    required this.transactionId,
    required this.donationDate,
    required this.donationType,
    required this.campaignTitle,
    required this.grossAmount,
    required this.gatewayFee,
    required this.platformFee,
    required this.totalFees,
    required this.refundAmount,
    required this.transferAmount,
    required this.merchantName,
    required this.merchantAccountId,
    required this.paymentId,
    required this.refundId,
    required this.transferCount,
    required this.settlementStatus,
  });

  factory CharityPayoutRow.fromJson(Map<String, dynamic> json) {
    return CharityPayoutRow(
      donationId: _asInt(json['donation_id']),
      transactionId: _asString(json['transaction_id']),
      donationDate: _asDateTime(json['donation_date']),
      donationType: _asString(json['donation_type']),
      campaignTitle: _nullableString(json['campaign_title']),
      grossAmount: _asDouble(json['gross_amount']),
      gatewayFee: _asDouble(json['gateway_fee']),
      platformFee: _asDouble(json['platform_fee']),
      totalFees: _asDouble(json['total_fees']),
      refundAmount: _asDouble(json['refund_amount']),
      transferAmount: _asDouble(json['transfer_amount']),
      merchantName: _nullableString(json['merchant_name']),
      merchantAccountId: _nullableString(json['merchant_account_id']),
      paymentId: _nullableString(json['payment_id']),
      refundId: _nullableString(json['refund_id']),
      transferCount: _asInt(json['transfer_count']),
      settlementStatus: _asString(
        json['settlement_status'],
        fallback: 'PENDING_SETTLEMENT',
      ),
    );
  }

  final int donationId;
  final String transactionId;
  final DateTime? donationDate;
  final String donationType;
  final String? campaignTitle;
  final double grossAmount;
  final double gatewayFee;
  final double platformFee;
  final double totalFees;
  final double refundAmount;
  final double transferAmount;
  final String? merchantName;
  final String? merchantAccountId;
  final String? paymentId;
  final String? refundId;
  final int transferCount;
  final String settlementStatus;

  String get purpose => campaignTitle ?? 'General charity donation';

  bool get isSettled => settlementStatus == 'SETTLED';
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

DateTime? _asDateTime(Object? value) => DateTime.tryParse(_asString(value));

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
