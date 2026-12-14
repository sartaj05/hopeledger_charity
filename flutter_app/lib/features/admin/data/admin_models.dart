import '../../campaigns/data/campaign_models.dart';
import '../../notifications/data/notification_repository.dart';

class AdminOverview {
  const AdminOverview({
    required this.totalUsers,
    required this.activeUsers,
    required this.blockedUsers,
    required this.totalCharities,
    required this.approvedCharities,
    required this.totalCampaigns,
    required this.activeCampaigns,
    required this.totalHelpRequests,
    required this.pendingHelpRequests,
    required this.verifiedHelpRequests,
    required this.totalDonations,
    required this.totalDonationAmount,
    required this.pendingDonations,
    required this.failedDonations,
    required this.donationSuccessRate,
    required this.openFraudAlerts,
  });

  factory AdminOverview.fromJson(Map<String, dynamic> json) {
    return AdminOverview(
      totalUsers: _int(json['total_users']),
      activeUsers: _int(json['active_users']),
      blockedUsers: _int(json['blocked_users']),
      totalCharities: _int(json['total_charities']),
      approvedCharities: _int(json['approved_charities']),
      totalCampaigns: _int(json['total_campaigns']),
      activeCampaigns: _int(json['active_campaigns']),
      totalHelpRequests: _int(json['total_help_requests']),
      pendingHelpRequests: _int(json['pending_help_requests']),
      verifiedHelpRequests: _int(json['verified_help_requests']),
      totalDonations: _int(json['total_donations']),
      totalDonationAmount: _number(json['total_donation_amount']),
      pendingDonations: _int(json['pending_donations']),
      failedDonations: _int(json['failed_donations']),
      donationSuccessRate: _number(json['donation_success_rate']),
      openFraudAlerts: _int(json['open_fraud_alerts']),
    );
  }

  final int totalUsers;
  final int activeUsers;
  final int blockedUsers;
  final int totalCharities;
  final int approvedCharities;
  final int totalCampaigns;
  final int activeCampaigns;
  final int totalHelpRequests;
  final int pendingHelpRequests;
  final int verifiedHelpRequests;
  final int totalDonations;
  final double totalDonationAmount;
  final int pendingDonations;
  final int failedDonations;
  final double donationSuccessRate;
  final int openFraudAlerts;
}

class OperationalHealthCheck {
  const OperationalHealthCheck({
    required this.key,
    required this.label,
    required this.status,
    required this.detail,
  });

  factory OperationalHealthCheck.fromJson(Map<String, dynamic> json) {
    return OperationalHealthCheck(
      key: _text(json['key'], fallback: 'check'),
      label: _text(json['label'], fallback: 'Health check'),
      status: _text(json['status'], fallback: 'WARN'),
      detail: _text(json['detail'], fallback: 'No diagnostic detail.'),
    );
  }

  final String key;
  final String label;
  final String status;
  final String detail;

  bool get isPass => status == 'PASS';
  bool get isFail => status == 'FAIL';
}

class OperationalAlert {
  const OperationalAlert({
    required this.code,
    required this.title,
    required this.severity,
    required this.metric,
    required this.value,
    required this.threshold,
  });

  factory OperationalAlert.fromJson(Map<String, dynamic> json) {
    return OperationalAlert(
      code: _text(json['code'], fallback: 'ALERT'),
      title: _text(json['title'], fallback: 'Operational threshold exceeded.'),
      severity: _text(json['severity'], fallback: 'MEDIUM'),
      metric: _text(json['metric'], fallback: 'metric'),
      value: _int(json['value']),
      threshold: _int(json['threshold']),
    );
  }

  final String code;
  final String title;
  final String severity;
  final String metric;
  final int value;
  final int threshold;
}

class OperationalHealthData {
  const OperationalHealthData({
    required this.checkedAt,
    required this.overall,
    required this.checks,
    required this.metrics,
    required this.thresholds,
    required this.alerts,
  });

  factory OperationalHealthData.fromJson(Map<String, dynamic> json) {
    return OperationalHealthData(
      checkedAt: _date(json['checked_at']),
      overall: _text(json['overall'], fallback: 'DEGRADED'),
      checks: _asList(
        json['checks'],
      ).map(OperationalHealthCheck.fromJson).toList(),
      metrics: _asMap(
        json['metrics'],
      ).map((key, value) => MapEntry(key, _int(value))),
      thresholds: _asMap(
        json['thresholds'],
      ).map((key, value) => MapEntry(key, _int(value))),
      alerts: _asList(json['alerts']).map(OperationalAlert.fromJson).toList(),
    );
  }

  final DateTime? checkedAt;
  final String overall;
  final List<OperationalHealthCheck> checks;
  final Map<String, int> metrics;
  final Map<String, int> thresholds;
  final List<OperationalAlert> alerts;

  int metric(String key) => metrics[key] ?? 0;
}

class PendingApprovals {
  const PendingApprovals({
    required this.pendingCharities,
    required this.pendingCharityAccounts,
    required this.pendingCharityProfiles,
    required this.pendingHelpRequests,
    required this.pendingCampaigns,
    required this.totalPendingApprovals,
  });

  factory PendingApprovals.fromJson(Map<String, dynamic> json) {
    return PendingApprovals(
      pendingCharities: _int(json['pending_charities']),
      pendingCharityAccounts: _int(json['pending_charity_accounts']),
      pendingCharityProfiles: _int(json['pending_charity_profiles']),
      pendingHelpRequests: _int(json['pending_help_requests']),
      pendingCampaigns: _int(json['pending_campaigns']),
      totalPendingApprovals: _int(json['total_pending_approvals']),
    );
  }

  final int pendingCharities;
  final int pendingCharityAccounts;
  final int pendingCharityProfiles;
  final int pendingHelpRequests;
  final int pendingCampaigns;
  final int totalPendingApprovals;
}

class AdminActivity {
  const AdminActivity({
    required this.type,
    required this.title,
    required this.description,
    required this.createdAt,
  });

  factory AdminActivity.fromJson(Map<String, dynamic> json) {
    return AdminActivity(
      type: _text(json['activity_type'], fallback: 'ACTIVITY'),
      title: _text(json['title'], fallback: 'Platform activity'),
      description: _text(
        json['description'],
        fallback: 'No details available.',
      ),
      createdAt: _date(json['created_at']),
    );
  }

  final String type;
  final String title;
  final String description;
  final DateTime? createdAt;
}

class CharityApprovalData {
  const CharityApprovalData({
    required this.summary,
    required this.pending,
    required this.approved,
    required this.rejected,
  });

  final Map<String, dynamic> summary;
  final List<CharityApprovalRecord> pending;
  final List<CharityApprovalRecord> approved;
  final List<CharityApprovalRecord> rejected;

  int summaryValue(String key) => _int(summary[key]);
}

class CampaignApprovalData {
  const CampaignApprovalData({
    required this.summary,
    required this.pending,
    required this.active,
    required this.rejected,
    required this.completed,
  });

  final Map<String, dynamic> summary;
  final List<CampaignSummary> pending;
  final List<CampaignSummary> active;
  final List<CampaignSummary> rejected;
  final List<CampaignSummary> completed;

  int summaryValue(String key) => _int(summary[key]);
}

class CampaignContentReport {
  const CampaignContentReport({
    required this.id,
    required this.campaignId,
    required this.campaignTitle,
    required this.charityName,
    required this.reporterEmail,
    required this.reason,
    required this.details,
    required this.status,
    required this.reviewerNote,
    required this.createdAt,
    required this.reviewedAt,
  });

  factory CampaignContentReport.fromJson(Map<String, dynamic> json) {
    return CampaignContentReport(
      id: _int(json['id']),
      campaignId: _int(json['campaign']),
      campaignTitle: _text(json['campaign_title'], fallback: 'Campaign'),
      charityName: _text(json['charity_name'], fallback: 'Charity'),
      reporterEmail: _nullableText(json['reporter_email']),
      reason: _text(json['reason'], fallback: 'OTHER'),
      details: _text(json['details'], fallback: 'No report details.'),
      status: _text(json['status'], fallback: 'OPEN'),
      reviewerNote: _text(json['reviewer_note']),
      createdAt: _date(json['created_at']),
      reviewedAt: _date(json['reviewed_at']),
    );
  }

  final int id;
  final int campaignId;
  final String campaignTitle;
  final String charityName;
  final String? reporterEmail;
  final String reason;
  final String details;
  final String status;
  final String reviewerNote;
  final DateTime? createdAt;
  final DateTime? reviewedAt;

  bool get isOpen => status == 'OPEN' || status == 'UNDER_REVIEW';
  bool get isFinal => status == 'ACTIONED' || status == 'DISMISSED';
}

class MediaTakedownRequest {
  const MediaTakedownRequest({
    required this.id,
    required this.attachmentId,
    required this.attachmentType,
    required this.attachmentCaption,
    required this.campaignId,
    required this.campaignTitle,
    required this.charityName,
    required this.requesterEmail,
    required this.reason,
    required this.status,
    required this.reviewerNote,
    required this.createdAt,
  });

  factory MediaTakedownRequest.fromJson(Map<String, dynamic> json) {
    return MediaTakedownRequest(
      id: _int(json['id']),
      attachmentId: _int(json['attachment']),
      attachmentType: _text(json['attachment_type'], fallback: 'PHOTO'),
      attachmentCaption: _text(json['attachment_caption']),
      campaignId: _int(json['campaign_id']),
      campaignTitle: _text(json['campaign_title'], fallback: 'Campaign'),
      charityName: _text(json['charity_name'], fallback: 'Charity'),
      requesterEmail: _nullableText(
        json['requester_email'] ?? json['requester_user_email'],
      ),
      reason: _text(json['reason'], fallback: 'No reason provided.'),
      status: _text(json['status'], fallback: 'OPEN'),
      reviewerNote: _text(json['reviewer_note']),
      createdAt: _date(json['created_at']),
    );
  }

  final int id;
  final int attachmentId;
  final String attachmentType;
  final String attachmentCaption;
  final int campaignId;
  final String campaignTitle;
  final String charityName;
  final String? requesterEmail;
  final String reason;
  final String status;
  final String reviewerNote;
  final DateTime? createdAt;

  bool get isFinal => status == 'REMOVED' || status == 'DISMISSED';
}

class NotificationTemplate {
  const NotificationTemplate({
    required this.id,
    required this.notificationType,
    required this.notificationTypeLabel,
    required this.titleTemplate,
    required this.messageTemplate,
    required this.isActive,
    required this.updatedByEmail,
    required this.updatedAt,
  });

  factory NotificationTemplate.fromJson(Map<String, dynamic> json) {
    return NotificationTemplate(
      id: _int(json['id']),
      notificationType: _text(json['notification_type']),
      notificationTypeLabel: _text(
        json['notification_type_label'],
        fallback: _text(json['notification_type']),
      ),
      titleTemplate: _text(json['title_template']),
      messageTemplate: _text(json['message_template']),
      isActive: _bool(json['is_active']),
      updatedByEmail: _nullableText(json['updated_by_email']),
      updatedAt: _date(json['updated_at']),
    );
  }

  final int id;
  final String notificationType;
  final String notificationTypeLabel;
  final String titleTemplate;
  final String messageTemplate;
  final bool isActive;
  final String? updatedByEmail;
  final DateTime? updatedAt;
}

class NotificationTemplateListData {
  const NotificationTemplateListData({
    required this.templates,
    required this.availableTypes,
  });

  final List<NotificationTemplate> templates;
  final List<NotificationTypeOption> availableTypes;
}

class NotificationDeliveryTypeSummary {
  const NotificationDeliveryTypeSummary({
    required this.notificationType,
    required this.count,
    required this.sent,
    required this.failed,
  });

  factory NotificationDeliveryTypeSummary.fromJson(Map<String, dynamic> json) {
    return NotificationDeliveryTypeSummary(
      notificationType: _text(json['notification_type'], fallback: 'UNKNOWN'),
      count: _int(json['count']),
      sent: _int(json['sent']),
      failed: _int(json['failed']),
    );
  }

  final String notificationType;
  final int count;
  final int sent;
  final int failed;
}

class NotificationDeliveryAnalytics {
  const NotificationDeliveryAnalytics({
    required this.days,
    required this.totalDeliveries,
    required this.sentCount,
    required this.sentRatePercent,
    required this.statusCounts,
    required this.byType,
  });

  factory NotificationDeliveryAnalytics.fromJson(Map<String, dynamic> json) {
    return NotificationDeliveryAnalytics(
      days: _int(json['days'], fallback: 30),
      totalDeliveries: _int(json['total_deliveries']),
      sentCount: _int(json['sent_count']),
      sentRatePercent: _number(json['sent_rate_percent']),
      statusCounts: _asMap(
        json['status_counts'],
      ).map((key, value) => MapEntry(key, _int(value))),
      byType: _asList(
        json['by_notification_type'],
      ).map(NotificationDeliveryTypeSummary.fromJson).toList(),
    );
  }

  final int days;
  final int totalDeliveries;
  final int sentCount;
  final double sentRatePercent;
  final Map<String, int> statusCounts;
  final List<NotificationDeliveryTypeSummary> byType;
}

class CharityApprovalRecord {
  const CharityApprovalRecord({
    required this.id,
    required this.charityProfileId,
    required this.username,
    required this.email,
    required this.organizationName,
    required this.registrationNumber,
    required this.organizationRegistrationNumber,
    required this.contactPersonName,
    required this.contactEmail,
    required this.contactPhone,
    required this.city,
    required this.state,
    required this.status,
    required this.profileStatus,
    required this.hasCharityProfile,
    required this.createdAt,
    required this.fcraStatus,
    required this.fcraRegistrationNumber,
    required this.fcraPriorPermissionReference,
    required this.acceptsForeignDonations,
  });

  factory CharityApprovalRecord.fromJson(Map<String, dynamic> json) {
    return CharityApprovalRecord(
      id: _int(json['id']),
      charityProfileId: json['charity_profile_id'] == null
          ? null
          : _int(json['charity_profile_id']),
      username: _text(json['username'], fallback: 'Charity account'),
      email: _text(json['email'], fallback: 'No email'),
      organizationName: _text(
        json['organization_name'],
        fallback: 'Profile not created',
      ),
      registrationNumber: _nullableText(json['charity_registration_number']),
      organizationRegistrationNumber: _nullableText(
        json['organization_registration_number'],
      ),
      contactPersonName: _nullableText(json['contact_person_name']),
      contactEmail: _nullableText(json['contact_email']),
      contactPhone: _nullableText(json['contact_phone']),
      city: _nullableText(json['city']),
      state: _nullableText(json['state']),
      status: _text(json['status'], fallback: 'PENDING'),
      profileStatus: _text(json['profile_status'], fallback: 'NOT_CREATED'),
      hasCharityProfile: _bool(json['has_charity_profile']),
      createdAt: _date(json['created_at']),
      fcraStatus: _text(json['fcra_status'], fallback: 'NOT_APPLICABLE'),
      fcraRegistrationNumber: _text(json['fcra_registration_number']),
      fcraPriorPermissionReference: _text(
        json['fcra_prior_permission_reference'],
      ),
      acceptsForeignDonations: _bool(json['accepts_foreign_donations']),
    );
  }

  final int id;
  final int? charityProfileId;
  final String username;
  final String email;
  final String organizationName;
  final String? registrationNumber;
  final String? organizationRegistrationNumber;
  final String? contactPersonName;
  final String? contactEmail;
  final String? contactPhone;
  final String? city;
  final String? state;
  final String status;
  final String profileStatus;
  final bool hasCharityProfile;
  final DateTime? createdAt;
  final String fcraStatus;
  final String fcraRegistrationNumber;
  final String fcraPriorPermissionReference;
  final bool acceptsForeignDonations;

  String get location {
    final values = [
      city,
      state,
    ].whereType<String>().where((item) => item.isNotEmpty);
    return values.isEmpty ? 'Location not provided' : values.join(', ');
  }
}

class HelpRequestApprovalRecord {
  const HelpRequestApprovalRecord({
    required this.id,
    required this.title,
    required this.fullName,
    required this.category,
    required this.requiredAmount,
    required this.receivedAmount,
    required this.city,
    required this.state,
    required this.verificationStatus,
    required this.isUrgent,
    required this.createdAt,
    required this.documents,
  });

  factory HelpRequestApprovalRecord.fromJson(Map<String, dynamic> json) {
    return HelpRequestApprovalRecord(
      id: _int(json['id']),
      title: _text(json['title'], fallback: 'Help request'),
      fullName: _text(json['full_name'], fallback: 'Beneficiary'),
      category: _text(json['category'], fallback: 'General'),
      requiredAmount: _number(json['required_amount']),
      receivedAmount: _number(json['received_amount']),
      city: _nullableText(json['city']),
      state: _nullableText(json['state']),
      verificationStatus: _text(
        json['verification_status'],
        fallback: 'PENDING',
      ),
      isUrgent: _bool(json['is_urgent']),
      createdAt: _date(json['created_at']),
      documents: json['documents'] is List
          ? (json['documents'] as List).length
          : _int(json['documents_count']),
    );
  }

  final int id;
  final String title;
  final String fullName;
  final String category;
  final double requiredAmount;
  final double receivedAmount;
  final String? city;
  final String? state;
  final String verificationStatus;
  final bool isUrgent;
  final DateTime? createdAt;
  final int documents;

  double get remainingAmount =>
      (requiredAmount - receivedAmount).clamp(0, double.infinity).toDouble();
}

class FraudSummary {
  const FraudSummary({
    required this.totalAlerts,
    required this.openAlerts,
    required this.reviewedAlerts,
    required this.resolvedAlerts,
    required this.falsePositiveAlerts,
    required this.highAlerts,
    this.highRiskProfiles = 0,
    this.activeSettlementHolds = 0,
  });

  factory FraudSummary.fromJson(Map<String, dynamic> json) {
    return FraudSummary(
      totalAlerts: _int(json['total_alerts']),
      openAlerts: _int(json['open_alerts']),
      reviewedAlerts: _int(json['reviewed_alerts']),
      resolvedAlerts: _int(json['resolved_alerts']),
      falsePositiveAlerts: _int(json['false_positive_alerts']),
      highAlerts: _int(json['high_alerts']),
      highRiskProfiles: _int(json['high_risk_profiles']),
      activeSettlementHolds: _int(json['active_settlement_holds']),
    );
  }

  final int totalAlerts;
  final int openAlerts;
  final int reviewedAlerts;
  final int resolvedAlerts;
  final int falsePositiveAlerts;
  final int highAlerts;
  final int highRiskProfiles;
  final int activeSettlementHolds;
}

class SettlementHoldRecord {
  const SettlementHoldRecord({
    required this.id,
    required this.donationId,
    required this.transactionId,
    required this.donorEmail,
    required this.riskProfileId,
    required this.riskScore,
    required this.reason,
    required this.status,
    required this.reviewNote,
    required this.reviewedAt,
    required this.createdAt,
  });

  factory SettlementHoldRecord.fromJson(Map<String, dynamic> json) {
    return SettlementHoldRecord(
      id: _int(json['id']),
      donationId: _int(json['donation']),
      transactionId: _nullableText(json['transaction_id']),
      donorEmail: _nullableText(json['donor_email']),
      riskProfileId: _int(json['risk_profile']),
      riskScore: _int(json['risk_score']),
      reason: _text(json['reason'], fallback: 'Settlement requires review.'),
      status: _text(json['status'], fallback: 'ACTIVE'),
      reviewNote: _text(json['review_note']),
      reviewedAt: _date(json['reviewed_at']),
      createdAt: _date(json['created_at']),
    );
  }

  final int id;
  final int donationId;
  final String? transactionId;
  final String? donorEmail;
  final int riskProfileId;
  final int riskScore;
  final String reason;
  final String status;
  final String reviewNote;
  final DateTime? reviewedAt;
  final DateTime? createdAt;

  bool get isBlocking => status == 'ACTIVE' || status == 'CONFIRMED';
}

class FraudRiskProfileRecord {
  const FraudRiskProfileRecord({
    required this.id,
    required this.donorId,
    required this.donorEmail,
    required this.username,
    required this.riskScore,
    required this.riskBand,
    required this.status,
    required this.activeSignalCount,
    required this.signalSummary,
    required this.lastScannedAt,
    required this.activeHolds,
  });

  factory FraudRiskProfileRecord.fromJson(Map<String, dynamic> json) {
    return FraudRiskProfileRecord(
      id: _int(json['id']),
      donorId: _int(json['donor']),
      donorEmail: _nullableText(json['donor_email']),
      username: _nullableText(json['username']),
      riskScore: _int(json['risk_score']),
      riskBand: _text(json['risk_band'], fallback: 'LOW'),
      status: _text(json['status'], fallback: 'CLEAR'),
      activeSignalCount: _int(json['active_signal_count']),
      signalSummary: _asList(json['signal_summary']),
      lastScannedAt: _date(json['last_scanned_at']),
      activeHolds: _asList(
        json['active_holds'],
      ).map(SettlementHoldRecord.fromJson).toList(),
    );
  }

  final int id;
  final int donorId;
  final String? donorEmail;
  final String? username;
  final int riskScore;
  final String riskBand;
  final String status;
  final int activeSignalCount;
  final List<Map<String, dynamic>> signalSummary;
  final DateTime? lastScannedAt;
  final List<SettlementHoldRecord> activeHolds;

  bool get requiresReview => status == 'REVIEW' || status == 'HOLD';
}

class FraudRiskProfileListData {
  const FraudRiskProfileListData({
    required this.profiles,
    required this.currentListCount,
  });

  factory FraudRiskProfileListData.fromJson(Map<String, dynamic> json) {
    return FraudRiskProfileListData(
      profiles: _asList(
        json['results'],
      ).map(FraudRiskProfileRecord.fromJson).toList(),
      currentListCount: _int(json['current_list_count']),
    );
  }

  final List<FraudRiskProfileRecord> profiles;
  final int currentListCount;
}

class FraudAlertRecord {
  const FraudAlertRecord({
    required this.id,
    required this.alertType,
    required this.severity,
    required this.status,
    required this.title,
    required this.description,
    required this.riskScore,
    required this.riskBand,
    required this.userEmail,
    required this.username,
    required this.transactionId,
    required this.donationAmount,
    required this.donationType,
    required this.receiverName,
    required this.resolutionNote,
    required this.createdAt,
    this.caseNotes = const [],
    this.appeals = const [],
  });

  factory FraudAlertRecord.fromJson(Map<String, dynamic> json) {
    return FraudAlertRecord(
      id: _int(json['id']),
      alertType: _text(json['alert_type'], fallback: 'FRAUD_ALERT'),
      severity: _text(json['severity'], fallback: 'MEDIUM'),
      status: _text(json['status'], fallback: 'OPEN'),
      title: _text(json['title'], fallback: 'Fraud alert'),
      description: _text(json['description'], fallback: 'Review this alert.'),
      riskScore: _int(json['risk_score']),
      riskBand: _text(json['risk_band'], fallback: 'MEDIUM'),
      userEmail: _nullableText(json['user_email']),
      username: _nullableText(json['username']),
      transactionId: _nullableText(json['transaction_id']),
      donationAmount: _number(json['donation_amount']),
      donationType: _nullableText(json['donation_type']),
      receiverName: _nullableText(json['receiver_name']),
      resolutionNote: _nullableText(json['resolution_note']),
      createdAt: _date(json['created_at']),
      caseNotes: _asList(
        json['case_notes'],
      ).map(FraudCaseNoteRecord.fromJson).toList(),
      appeals: _asList(
        json['appeals'],
      ).map(FraudAppealRecord.fromJson).toList(),
    );
  }

  final int id;
  final String alertType;
  final String severity;
  final String status;
  final String title;
  final String description;
  final int riskScore;
  final String riskBand;
  final String? userEmail;
  final String? username;
  final String? transactionId;
  final double donationAmount;
  final String? donationType;
  final String? receiverName;
  final String? resolutionNote;
  final DateTime? createdAt;
  final List<FraudCaseNoteRecord> caseNotes;
  final List<FraudAppealRecord> appeals;

  bool get canReview => status == 'OPEN';
  bool get canResolve => status == 'OPEN' || status == 'REVIEWED';
}

class FraudRuleRecord {
  const FraudRuleRecord({
    required this.id,
    required this.ruleCode,
    required this.name,
    required this.description,
    required this.alertType,
    required this.enabled,
    required this.amountThreshold,
    required this.countThreshold,
    required this.lookbackHours,
    required this.lookbackMinutes,
    required this.severity,
    required this.riskScore,
    required this.updatedAt,
  });

  factory FraudRuleRecord.fromJson(Map<String, dynamic> json) {
    return FraudRuleRecord(
      id: _int(json['id']),
      ruleCode: _text(json['rule_code']),
      name: _text(json['name'], fallback: 'Fraud rule'),
      description: _text(json['description']),
      alertType: _text(json['alert_type']),
      enabled: _bool(json['enabled']),
      amountThreshold: json['amount_threshold'] == null
          ? null
          : _number(json['amount_threshold']),
      countThreshold: json['count_threshold'] == null
          ? null
          : _int(json['count_threshold']),
      lookbackHours: _int(json['lookback_hours'], fallback: 24),
      lookbackMinutes: _int(json['lookback_minutes'], fallback: 10),
      severity: _text(json['severity'], fallback: 'MEDIUM'),
      riskScore: _int(json['risk_score'], fallback: 50),
      updatedAt: _date(json['updated_at']),
    );
  }

  final int id;
  final String ruleCode;
  final String name;
  final String description;
  final String alertType;
  final bool enabled;
  final double? amountThreshold;
  final int? countThreshold;
  final int lookbackHours;
  final int lookbackMinutes;
  final String severity;
  final int riskScore;
  final DateTime? updatedAt;
}

class FraudCaseNoteRecord {
  const FraudCaseNoteRecord({
    required this.id,
    required this.authorEmail,
    required this.note,
    required this.isInternal,
    required this.createdAt,
  });

  factory FraudCaseNoteRecord.fromJson(Map<String, dynamic> json) {
    return FraudCaseNoteRecord(
      id: _int(json['id']),
      authorEmail: _nullableText(json['author_email']),
      note: _text(json['note']),
      isInternal: _bool(json['is_internal']),
      createdAt: _date(json['created_at']),
    );
  }

  final int id;
  final String? authorEmail;
  final String note;
  final bool isInternal;
  final DateTime? createdAt;
}

class FraudAppealRecord {
  const FraudAppealRecord({
    required this.id,
    required this.submittedByEmail,
    required this.reason,
    required this.status,
    required this.response,
    required this.reviewedByEmail,
    required this.reviewedAt,
    required this.createdAt,
  });

  factory FraudAppealRecord.fromJson(Map<String, dynamic> json) {
    return FraudAppealRecord(
      id: _int(json['id']),
      submittedByEmail: _nullableText(json['submitted_by_email']),
      reason: _text(json['reason']),
      status: _text(json['status'], fallback: 'SUBMITTED'),
      response: _text(json['response']),
      reviewedByEmail: _nullableText(json['reviewed_by_email']),
      reviewedAt: _date(json['reviewed_at']),
      createdAt: _date(json['created_at']),
    );
  }

  final int id;
  final String? submittedByEmail;
  final String reason;
  final String status;
  final String response;
  final String? reviewedByEmail;
  final DateTime? reviewedAt;
  final DateTime? createdAt;

  bool get canReview => status == 'SUBMITTED' || status == 'UNDER_REVIEW';
}

class AuditLogSummary {
  const AuditLogSummary({
    required this.totalLogs,
    required this.highLogs,
    required this.criticalLogs,
    required this.userActions,
    required this.charityActions,
    required this.campaignActions,
    required this.fraudActions,
  });

  factory AuditLogSummary.fromJson(Map<String, dynamic> json) {
    return AuditLogSummary(
      totalLogs: _int(json['total_logs']),
      highLogs: _int(json['high_logs']),
      criticalLogs: _int(json['critical_logs']),
      userActions: _int(json['user_actions']),
      charityActions: _int(json['charity_actions']),
      campaignActions: _int(json['campaign_actions']),
      fraudActions: _int(json['fraud_actions']),
    );
  }

  final int totalLogs;
  final int highLogs;
  final int criticalLogs;
  final int userActions;
  final int charityActions;
  final int campaignActions;
  final int fraudActions;
}

class AuditLogRecord {
  const AuditLogRecord({
    required this.id,
    required this.actorEmail,
    required this.actorUsername,
    required this.actionType,
    required this.actionLabel,
    required this.severity,
    required this.severityLabel,
    required this.targetModel,
    required this.targetId,
    required this.targetDisplay,
    required this.message,
    required this.ipAddress,
    required this.metadata,
    required this.createdAt,
  });

  factory AuditLogRecord.fromJson(Map<String, dynamic> json) {
    return AuditLogRecord(
      id: _int(json['id']),
      actorEmail: _text(json['actor_email'], fallback: 'System / unknown'),
      actorUsername: _nullableText(json['actor_username']),
      actionType: _text(json['action_type'], fallback: 'OTHER'),
      actionLabel: _text(json['action_label'], fallback: 'Other'),
      severity: _text(json['severity'], fallback: 'LOW'),
      severityLabel: _text(json['severity_label'], fallback: 'Low'),
      targetModel: _nullableText(json['target_model']),
      targetId: _nullableText(json['target_id']),
      targetDisplay: _nullableText(json['target_display']),
      message: _text(json['message'], fallback: 'No audit message.'),
      ipAddress: _nullableText(json['ip_address']),
      metadata: _asMap(json['metadata']),
      createdAt: _date(json['created_at']),
    );
  }

  final int id;
  final String actorEmail;
  final String? actorUsername;
  final String actionType;
  final String actionLabel;
  final String severity;
  final String severityLabel;
  final String? targetModel;
  final String? targetId;
  final String? targetDisplay;
  final String message;
  final String? ipAddress;
  final Map<String, dynamic> metadata;
  final DateTime? createdAt;
}

class AuditLogPage {
  const AuditLogPage({
    required this.results,
    required this.summary,
    required this.count,
    required this.hasNext,
    required this.hasPrevious,
  });

  final List<AuditLogRecord> results;
  final AuditLogSummary summary;
  final int count;
  final bool hasNext;
  final bool hasPrevious;
}

class AnalyticsOverview {
  const AnalyticsOverview({
    required this.totalUsers,
    required this.activeUsers,
    required this.blockedUsers,
    required this.totalCharities,
    required this.approvedCharities,
    required this.totalCampaigns,
    required this.activeCampaigns,
    required this.totalHelpRequests,
    required this.pendingHelpRequests,
    required this.verifiedHelpRequests,
    required this.totalDonations,
    required this.totalDonationAmount,
    required this.pendingDonations,
    required this.failedDonations,
    required this.donationSuccessRate,
    required this.campaignGoalAmount,
    required this.campaignCollectedAmount,
    required this.openFraudAlerts,
  });

  factory AnalyticsOverview.fromJson(Map<String, dynamic> json) {
    return AnalyticsOverview(
      totalUsers: _int(json['total_users']),
      activeUsers: _int(json['active_users']),
      blockedUsers: _int(json['blocked_users']),
      totalCharities: _int(json['total_charities']),
      approvedCharities: _int(json['approved_charities']),
      totalCampaigns: _int(json['total_campaigns']),
      activeCampaigns: _int(json['active_campaigns']),
      totalHelpRequests: _int(json['total_help_requests']),
      pendingHelpRequests: _int(json['pending_help_requests']),
      verifiedHelpRequests: _int(json['verified_help_requests']),
      totalDonations: _int(json['total_donations']),
      totalDonationAmount: _number(json['total_donation_amount']),
      pendingDonations: _int(json['pending_donations']),
      failedDonations: _int(json['failed_donations']),
      donationSuccessRate: _number(json['donation_success_rate']),
      campaignGoalAmount: _number(json['campaign_goal_amount']),
      campaignCollectedAmount: _number(json['campaign_collected_amount']),
      openFraudAlerts: _int(json['open_fraud_alerts']),
    );
  }

  final int totalUsers;
  final int activeUsers;
  final int blockedUsers;
  final int totalCharities;
  final int approvedCharities;
  final int totalCampaigns;
  final int activeCampaigns;
  final int totalHelpRequests;
  final int pendingHelpRequests;
  final int verifiedHelpRequests;
  final int totalDonations;
  final double totalDonationAmount;
  final int pendingDonations;
  final int failedDonations;
  final double donationSuccessRate;
  final double campaignGoalAmount;
  final double campaignCollectedAmount;
  final int openFraudAlerts;
}

class BreakdownItem {
  const BreakdownItem({
    required this.label,
    required this.value,
    this.count,
    this.amount,
  });

  factory BreakdownItem.fromJson(Map<String, dynamic> json) {
    return BreakdownItem(
      label: _text(json['label'], fallback: 'Other'),
      value: _int(json['value']),
      count: json['count'] == null ? null : _int(json['count']),
      amount: json['amount'] == null ? null : _number(json['amount']),
    );
  }

  final String label;
  final int value;
  final int? count;
  final double? amount;
}

class AnalyticsTrendPoint {
  const AnalyticsTrendPoint({
    required this.date,
    required this.label,
    required this.count,
    required this.amount,
  });

  factory AnalyticsTrendPoint.fromJson(Map<String, dynamic> json) {
    return AnalyticsTrendPoint(
      date: _date(json['date']),
      label: _text(json['label'], fallback: ''),
      count: _int(json['count']),
      amount: _number(json['amount']),
    );
  }

  final DateTime? date;
  final String label;
  final int count;
  final double amount;
}

class AnalyticsData {
  const AnalyticsData({
    required this.overview,
    required this.breakdowns,
    required this.dailyDonations,
    required this.periodDays,
    required this.audit,
  });

  factory AnalyticsData.fromJson(Map<String, dynamic> json) {
    final breakdownJson = _asMap(json['breakdowns']);
    final breakdowns = <String, List<BreakdownItem>>{};
    for (final entry in breakdownJson.entries) {
      if (entry.value is List) {
        breakdowns[entry.key] = (entry.value as List)
            .map(_asMap)
            .map(BreakdownItem.fromJson)
            .toList();
      }
    }

    final trends = _asMap(json['trends']);
    return AnalyticsData(
      overview: AnalyticsOverview.fromJson(_asMap(json['overview'])),
      breakdowns: breakdowns,
      dailyDonations: _asList(
        trends['daily_donations'],
      ).map(AnalyticsTrendPoint.fromJson).toList(),
      periodDays: _int(trends['period_days'], fallback: 7),
      audit: _asMap(json['audit']),
    );
  }

  final AnalyticsOverview overview;
  final Map<String, List<BreakdownItem>> breakdowns;
  final List<AnalyticsTrendPoint> dailyDonations;
  final int periodDays;
  final Map<String, dynamic> audit;

  int auditValue(String key) => _int(audit[key]);
}

class AdvancedReportData {
  const AdvancedReportData({
    required this.reportType,
    required this.availableReports,
    required this.summary,
    required this.results,
  });

  factory AdvancedReportData.fromJson(Map<String, dynamic> json) {
    final available = json['available_reports'] is List
        ? (json['available_reports'] as List)
              .map((item) => _text(item))
              .where((item) => item.isNotEmpty)
              .toList()
        : <String>[];
    return AdvancedReportData(
      reportType: _text(json['report_type'], fallback: 'SUMMARY'),
      availableReports: available,
      summary: _asMap(json['summary']),
      results: _asList(json['results']),
    );
  }

  final String reportType;
  final List<String> availableReports;
  final Map<String, dynamic> summary;
  final List<Map<String, dynamic>> results;

  Map<String, dynamic> section(String name) => _asMap(summary[name]);
}

class ReviewAssignmentRecord {
  const ReviewAssignmentRecord({
    required this.id,
    required this.targetType,
    required this.targetTypeLabel,
    required this.targetId,
    required this.targetDisplay,
    required this.assignedToEmail,
    required this.dueAt,
    required this.status,
    required this.statusLabel,
    required this.priority,
    required this.notes,
    required this.isOverdue,
  });

  factory ReviewAssignmentRecord.fromJson(Map<String, dynamic> json) {
    return ReviewAssignmentRecord(
      id: _int(json['id']),
      targetType: _text(json['target_type']),
      targetTypeLabel: _text(json['target_type_label']),
      targetId: _int(json['target_id']),
      targetDisplay: _text(json['target_display']),
      assignedToEmail: _nullableText(json['assigned_to_email']),
      dueAt: _date(json['due_at']),
      status: _text(json['status'], fallback: 'QUEUED'),
      statusLabel: _text(json['status_label']),
      priority: _int(json['priority']),
      notes: _text(json['notes']),
      isOverdue: _bool(json['is_overdue']),
    );
  }

  final int id;
  final String targetType;
  final String targetTypeLabel;
  final int targetId;
  final String targetDisplay;
  final String? assignedToEmail;
  final DateTime? dueAt;
  final String status;
  final String statusLabel;
  final int priority;
  final String notes;
  final bool isOverdue;
}

class ReviewQueueData {
  const ReviewQueueData({required this.summary, required this.results});

  factory ReviewQueueData.fromJson(Map<String, dynamic> json) {
    return ReviewQueueData(
      summary: _asMap(json['summary']),
      results: _asList(
        json['results'],
      ).map(ReviewAssignmentRecord.fromJson).toList(),
    );
  }

  final Map<String, dynamic> summary;
  final List<ReviewAssignmentRecord> results;

  int summaryValue(String key) => _int(summary[key]);
}

int _int(Object? value, {int fallback = 0}) =>
    int.tryParse('$value') ?? fallback;

double _number(Object? value) => double.tryParse('$value') ?? 0;

String _text(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

String? _nullableText(Object? value) {
  final text = _text(value);
  return text.isEmpty ? null : text;
}

bool _bool(Object? value) {
  if (value is bool) return value;
  return '$value'.toLowerCase() == 'true';
}

DateTime? _date(Object? value) {
  final text = _text(value);
  return text.isEmpty ? null : DateTime.tryParse(text);
}

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is! List) return const [];
  return value.map(_asMap).toList();
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}
