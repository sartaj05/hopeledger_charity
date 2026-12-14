class RefundRequestSummary {
  const RefundRequestSummary({
    required this.id,
    required this.donationId,
    required this.transactionId,
    required this.amount,
    required this.donationStatus,
    required this.reason,
    required this.status,
    required this.charityReviewNote,
    required this.adminReviewNote,
    required this.gatewayRefundId,
    required this.failureMessage,
    required this.createdAt,
    required this.updatedAt,
  });

  factory RefundRequestSummary.fromJson(Map<String, dynamic> json) {
    return RefundRequestSummary(
      id: _asInt(json['id']),
      donationId: _asInt(json['donation_id']),
      transactionId: _asString(json['transaction_id']),
      amount: _asDouble(json['amount']),
      donationStatus: _asString(json['donation_status']),
      reason: _asString(json['reason']),
      status: _asString(json['status'], fallback: 'REQUESTED'),
      charityReviewNote: _asString(json['charity_review_note']),
      adminReviewNote: _asString(json['admin_review_note']),
      gatewayRefundId: _nullableString(json['gateway_refund_id']),
      failureMessage: _asString(json['failure_message']),
      createdAt: _asDateTime(json['created_at']),
      updatedAt: _asDateTime(json['updated_at']),
    );
  }

  final int id;
  final int donationId;
  final String transactionId;
  final double amount;
  final String donationStatus;
  final String reason;
  final String status;
  final String charityReviewNote;
  final String adminReviewNote;
  final String? gatewayRefundId;
  final String failureMessage;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  bool get isInProgress => const {
    'REQUESTED',
    'CHARITY_APPROVED',
    'ADMIN_APPROVED',
    'PROCESSING',
  }.contains(status);

  bool get canRequestAgain => !isInProgress && status != 'COMPLETED';

  String get statusLabel {
    switch (status) {
      case 'CHARITY_APPROVED':
        return 'Charity approved';
      case 'CHARITY_REJECTED':
        return 'Charity rejected';
      case 'ADMIN_APPROVED':
        return 'Admin approved';
      case 'ADMIN_REJECTED':
        return 'Admin rejected';
      case 'PROCESSING':
        return 'Refund processing';
      case 'COMPLETED':
        return 'Refund completed';
      case 'FAILED':
        return 'Refund failed';
      default:
        return 'Refund requested';
    }
  }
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
