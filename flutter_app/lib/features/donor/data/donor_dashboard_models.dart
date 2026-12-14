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
    this.category,
    this.fullName,
    this.reason,
    this.businessType,
    this.beneficiaryRelationship,
    this.city,
    this.state,
    this.remainingAmount = 0,
    this.fundingPercentage = 0,
    this.isPublic = false,
    this.isBlocked = false,
    this.canReceiveDonations = false,
    this.documents = const [],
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
      category: _nullableText(json['category']),
      fullName: _nullableText(json['full_name']),
      reason: _nullableText(json['reason']),
      businessType: _nullableText(json['business_type']),
      beneficiaryRelationship: _nullableText(json['beneficiary_relationship']),
      city: _nullableText(json['city']),
      state: _nullableText(json['state']),
      remainingAmount: _number(json['remaining_amount']),
      fundingPercentage: _number(json['funding_percentage']),
      isPublic: _bool(json['is_public']),
      isBlocked: _bool(json['is_blocked']),
      canReceiveDonations: _bool(json['can_receive_donations']),
      documents: _documents(json['documents']),
    );
  }

  final int id;
  final String title;
  final String verificationStatus;
  final double requiredAmount;
  final double receivedAmount;
  final bool isUrgent;
  final DateTime? createdAt;
  final String? category;
  final String? fullName;
  final String? reason;
  final String? businessType;
  final String? beneficiaryRelationship;
  final String? city;
  final String? state;
  final double remainingAmount;
  final double fundingPercentage;
  final bool isPublic;
  final bool isBlocked;
  final bool canReceiveDonations;
  final List<HelpRequestDocumentSummary> documents;

  HelpRequestSummary copyWith({
    String? verificationStatus,
    bool? isPublic,
    bool? canReceiveDonations,
  }) {
    return HelpRequestSummary(
      id: id,
      title: title,
      verificationStatus: verificationStatus ?? this.verificationStatus,
      requiredAmount: requiredAmount,
      receivedAmount: receivedAmount,
      isUrgent: isUrgent,
      createdAt: createdAt,
      category: category,
      fullName: fullName,
      reason: reason,
      businessType: businessType,
      beneficiaryRelationship: beneficiaryRelationship,
      city: city,
      state: state,
      remainingAmount: remainingAmount,
      fundingPercentage: fundingPercentage,
      isPublic: isPublic ?? this.isPublic,
      isBlocked: isBlocked,
      canReceiveDonations: canReceiveDonations ?? this.canReceiveDonations,
      documents: documents,
    );
  }
}

class HelpRequestPageData {
  const HelpRequestPageData({
    required this.requests,
    required this.totalCount,
    required this.hasNext,
    required this.hasPrevious,
  });

  factory HelpRequestPageData.fromJson(Object? value) {
    final data = _asMap(value);
    final results = data['results'];
    final requests = results is List
        ? results
              .map((item) => HelpRequestSummary.fromJson(_asMap(item)))
              .toList()
        : <HelpRequestSummary>[];
    return HelpRequestPageData(
      requests: requests,
      totalCount: _asInt(data['count']),
      hasNext: data['next'] != null,
      hasPrevious: data['previous'] != null,
    );
  }

  final List<HelpRequestSummary> requests;
  final int totalCount;
  final bool hasNext;
  final bool hasPrevious;
}

class HelpRequestDocumentSummary {
  const HelpRequestDocumentSummary({
    required this.id,
    required this.documentType,
    required this.title,
    required this.downloadUrl,
    required this.isVerified,
    required this.createdAt,
  });

  factory HelpRequestDocumentSummary.fromJson(Map<String, dynamic> json) {
    return HelpRequestDocumentSummary(
      id: int.tryParse('${json['id'] ?? 0}') ?? 0,
      documentType: _text(json['document_type'], fallback: 'DOCUMENT'),
      title: _text(json['title'], fallback: 'Supporting document'),
      downloadUrl: _nullableText(json['download_url']),
      isVerified: _bool(json['is_verified']),
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}'),
    );
  }

  final int id;
  final String documentType;
  final String title;
  final String? downloadUrl;
  final bool isVerified;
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
    this.receiverType,
    this.message,
    this.refundedAt,
    this.createdAt,
    this.campaignId,
    this.charityId,
    this.helpRequestId,
    this.isAnonymous = false,
    this.isPublic = false,
    this.taxReceiptNumber,
    this.taxReceiptIssuedAt,
    this.taxReceiptDeliveryStatus,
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
      receiverType: _nullableText(json['receiver_type']),
      message: _nullableText(json['message']),
      refundedAt: DateTime.tryParse('${json['refunded_at'] ?? ''}'),
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}'),
      campaignId: _asNullableInt(json['campaign_id']),
      charityId: _asNullableInt(json['charity_id']),
      helpRequestId: _asNullableInt(json['help_request_id']),
      isAnonymous: _bool(json['is_anonymous']),
      isPublic: _bool(json['is_public']),
      taxReceiptNumber: _nullableText(json['tax_receipt_number']),
      taxReceiptIssuedAt: DateTime.tryParse(
        '${json['tax_receipt_issued_at'] ?? ''}',
      ),
      taxReceiptDeliveryStatus: _nullableText(
        json['tax_receipt_delivery_status'],
      ),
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
  final String? receiverType;
  final String? message;
  final DateTime? refundedAt;
  final DateTime? createdAt;
  final int? campaignId;
  final int? charityId;
  final int? helpRequestId;
  final bool isAnonymous;
  final bool isPublic;
  final String? taxReceiptNumber;
  final DateTime? taxReceiptIssuedAt;
  final String? taxReceiptDeliveryStatus;

  String get destination =>
      campaignTitle ?? charityName ?? helpRequestTitle ?? receiverName;

  bool get receiptAvailable => status == 'SUCCESS' || status == 'REFUNDED';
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

int? _asNullableInt(Object? value) {
  final text = value?.toString().trim();
  if (text == null || text.isEmpty || text == 'null') return null;
  return int.tryParse(text);
}

List<HelpRequestDocumentSummary> _documents(Object? value) {
  if (value is! List) return const [];
  return value
      .map((item) {
        if (item is Map<String, dynamic>) return item;
        if (item is Map) {
          return item.map((key, value) => MapEntry('$key', value));
        }
        return <String, dynamic>{};
      })
      .map(HelpRequestDocumentSummary.fromJson)
      .toList();
}

bool _bool(Object? value) {
  if (value is bool) return value;
  return value?.toString().toLowerCase() == 'true';
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;
