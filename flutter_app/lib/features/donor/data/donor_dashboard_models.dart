class DonorDashboardData {
  const DonorDashboardData({
    required this.helpRequests,
    required this.donations,
    required this.notifications,
  });

  final List<HelpRequestSummary> helpRequests;
  final List<DonationSummary> donations;
  final List<NotificationSummary> notifications;

  int get pendingRequests => helpRequests
      .where((request) => request.verificationStatus == 'PENDING')
      .length;

  int get verifiedRequests => helpRequests
      .where((request) => request.verificationStatus == 'VERIFIED')
      .length;

  double get totalDonated =>
      donations.fold(0, (total, donation) => total + donation.amount);
}

class HelpRequestSummary {
  const HelpRequestSummary({
    required this.id,
    required this.title,
    required this.verificationStatus,
    required this.requiredAmount,
    required this.receivedAmount,
    required this.isUrgent,
    required this.createdAt,
  });

  factory HelpRequestSummary.fromJson(Map<String, dynamic> json) {
    return HelpRequestSummary(
      id: int.tryParse('${json['id'] ?? 0}') ?? 0,
      title: _text(json['title'], fallback: 'Help request'),
      verificationStatus: _text(
        json['verification_status'],
        fallback: 'PENDING',
      ),
      requiredAmount: _number(json['required_amount']),
      receivedAmount: _number(json['received_amount']),
      isUrgent: _bool(json['is_urgent']),
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}'),
    );
  }

  final int id;
  final String title;
  final String verificationStatus;
  final double requiredAmount;
  final double receivedAmount;
  final bool isUrgent;
  final DateTime? createdAt;
}

class DonationSummary {
  const DonationSummary({
    required this.id,
    required this.transactionId,
    required this.amount,
    required this.status,
    required this.donationType,
    required this.receiverName,
    required this.donatedAt,
    required this.helpRequestTitle,
    required this.charityName,
    required this.campaignTitle,
  });

  factory DonationSummary.fromJson(Map<String, dynamic> json) {
    return DonationSummary(
      id: int.tryParse('${json['id'] ?? 0}') ?? 0,
      transactionId: _text(json['transaction_id'], fallback: 'Donation'),
      amount: _number(json['amount']),
      status: _text(json['status'], fallback: 'UNKNOWN'),
      donationType: _text(json['donation_type'], fallback: 'DONATION'),
      receiverName: _text(json['receiver_name'], fallback: 'HopeLedger'),
      donatedAt: DateTime.tryParse('${json['donated_at'] ?? ''}'),
      helpRequestTitle: _nullableText(json['help_request_title']),
      charityName: _nullableText(json['charity_name']),
      campaignTitle: _nullableText(json['campaign_title']),
    );
  }

  final int id;
  final String transactionId;
  final double amount;
  final String status;
  final String donationType;
  final String receiverName;
  final DateTime? donatedAt;
  final String? helpRequestTitle;
  final String? charityName;
  final String? campaignTitle;

  String get destination =>
      campaignTitle ?? charityName ?? helpRequestTitle ?? receiverName;
}

class NotificationSummary {
  const NotificationSummary({
    required this.id,
    required this.title,
    required this.message,
    required this.isRead,
    required this.createdAt,
    this.notificationType,
    this.targetModel,
    this.targetId,
    this.targetUrl,
    this.readAt,
  });

  factory NotificationSummary.fromJson(Map<String, dynamic> json) {
    return NotificationSummary(
      id: int.tryParse('${json['id'] ?? 0}') ?? 0,
      title: _text(json['title'], fallback: 'HopeLedger update'),
      message: _text(json['message'], fallback: 'You have a new update.'),
      isRead: _bool(json['is_read']),
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}'),
      notificationType:
          _nullableText(json['notification_type_label']) ??
          _nullableText(json['notification_type']),
      targetModel: _nullableText(json['target_model']),
      targetId: int.tryParse('${json['target_id'] ?? ''}'),
      targetUrl: _nullableText(json['target_url']),
      readAt: DateTime.tryParse('${json['read_at'] ?? ''}'),
    );
  }

  final int id;
  final String title;
  final String message;
  final bool isRead;
  final DateTime? createdAt;
  final String? notificationType;
  final String? targetModel;
  final int? targetId;
  final String? targetUrl;
  final DateTime? readAt;
}

String _text(Object? value, {required String fallback}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? fallback : text;
}

String? _nullableText(Object? value) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}

double _number(Object? value) => double.tryParse('$value') ?? 0;

bool _bool(Object? value) {
  if (value is bool) return value;
  return value?.toString().toLowerCase() == 'true';
}
