class CampaignImpactAttachment {
  const CampaignImpactAttachment({
    required this.id,
    required this.attachmentType,
    required this.caption,
    required this.isPublic,
    required this.consentStatus,
    required this.downloadUrl,
    required this.createdAt,
  });

  factory CampaignImpactAttachment.fromJson(Map<String, dynamic> json) {
    return CampaignImpactAttachment(
      id: _asInt(json['id']),
      attachmentType: _asString(json['attachment_type'], fallback: 'PHOTO'),
      caption: _asString(json['caption']),
      isPublic: _asBool(json['is_public']),
      consentStatus: _asString(
        json['consent_status'],
        fallback: 'NOT_REQUIRED',
      ),
      downloadUrl: _nullableString(json['download_url']),
      createdAt: _asDateTime(json['created_at']),
    );
  }

  final int id;
  final String attachmentType;
  final String caption;
  final bool isPublic;
  final String consentStatus;
  final String? downloadUrl;
  final DateTime? createdAt;

  bool get isPhoto => attachmentType == 'PHOTO';
  bool get consentConfirmed => consentStatus == 'CONFIRMED';
}

class CampaignImpactUpdate {
  const CampaignImpactUpdate({
    required this.id,
    required this.campaignId,
    required this.title,
    required this.description,
    required this.milestoneLabel,
    required this.milestonePercent,
    required this.amountSpent,
    required this.isPublished,
    required this.publishedAt,
    required this.attachments,
    required this.createdAt,
  });

  factory CampaignImpactUpdate.fromJson(Map<String, dynamic> json) {
    return CampaignImpactUpdate(
      id: _asInt(json['id']),
      campaignId: _asInt(json['campaign']),
      title: _asString(json['title']),
      description: _asString(json['description']),
      milestoneLabel: _asString(json['milestone_label']),
      milestonePercent: _asInt(json['milestone_percent']),
      amountSpent: json['amount_spent'] == null
          ? null
          : _asDouble(json['amount_spent']),
      isPublished: _asBool(json['is_published']),
      publishedAt: _asDateTime(json['published_at']),
      attachments: _asList(
        json['attachments'],
      ).map(CampaignImpactAttachment.fromJson).toList(),
      createdAt: _asDateTime(json['created_at']),
    );
  }

  final int id;
  final int campaignId;
  final String title;
  final String description;
  final String milestoneLabel;
  final int milestonePercent;
  final double? amountSpent;
  final bool isPublished;
  final DateTime? publishedAt;
  final List<CampaignImpactAttachment> attachments;
  final DateTime? createdAt;
}

class CampaignUpdateSubscription {
  const CampaignUpdateSubscription({
    required this.campaignId,
    required this.campaignTitle,
    required this.charityName,
    required this.subscribed,
    required this.notifyPush,
  });

  factory CampaignUpdateSubscription.fromJson(Map<String, dynamic> json) {
    return CampaignUpdateSubscription(
      campaignId: _asInt(json['campaign_id'] ?? json['campaign']),
      campaignTitle: _asString(json['campaign_title']),
      charityName: _asString(json['charity_name']),
      subscribed: _asBool(json['subscribed']),
      notifyPush: json['notify_push'] == null
          ? true
          : _asBool(json['notify_push']),
    );
  }

  final int campaignId;
  final String campaignTitle;
  final String charityName;
  final bool subscribed;
  final bool notifyPush;
}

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
    this.impactUpdates = const [],
    this.isSubscribed = false,
    this.shareUrl,
    this.shareImageUrl,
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
      impactUpdates: _asList(
        json['impact_updates'],
      ).map(CampaignImpactUpdate.fromJson).toList(),
      isSubscribed: _asBool(json['is_subscribed']),
      shareUrl: _nullableString(json['share_url']),
      shareImageUrl: _nullableString(json['share_image_url']),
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
  final List<CampaignImpactUpdate> impactUpdates;
  final bool isSubscribed;
  final String? shareUrl;
  final String? shareImageUrl;

  double get remainingAmount =>
      (goalAmount - collectedAmount).clamp(0, double.infinity).toDouble();

  int get progressPercent => progressPercentage.round().clamp(0, 100).toInt();

  bool get isActive => isActiveFromApi ?? (status == 'ACTIVE' && isPublic);

  bool get canEdit => status == 'PENDING' || status == 'REJECTED';

  String get displayCharityName =>
      charityName.isEmpty ? 'Verified charity' : charityName;
}

class CampaignPageData {
  const CampaignPageData({
    required this.campaigns,
    required this.totalCount,
    required this.hasNext,
    required this.hasPrevious,
  });

  factory CampaignPageData.fromJson(Object? value) {
    final data = _asMap(value);
    final results = data['results'];
    final campaigns = results is List
        ? results.map((item) => CampaignSummary.fromJson(_asMap(item))).toList()
        : <CampaignSummary>[];
    return CampaignPageData(
      campaigns: campaigns,
      totalCount: _asInt(data['count']),
      hasNext: data['next'] != null,
      hasPrevious: data['previous'] != null,
    );
  }

  final List<CampaignSummary> campaigns;
  final int totalCount;
  final bool hasNext;
  final bool hasPrevious;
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
