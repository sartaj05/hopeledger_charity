import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/admin/data/admin_models.dart';

void main() {
  test('maps admin overview and pending approval counts', () {
    final overview = AdminOverview.fromJson({
      'total_users': 48,
      'active_users': 42,
      'blocked_users': 2,
      'total_charities': 8,
      'approved_charities': 5,
      'total_campaigns': 12,
      'active_campaigns': 7,
      'total_help_requests': 21,
      'pending_help_requests': 3,
      'verified_help_requests': 15,
      'total_donations': 30,
      'total_donation_amount': '125000.50',
      'pending_donations': 1,
      'failed_donations': 2,
      'donation_success_rate': 90,
      'open_fraud_alerts': 4,
    });
    final pending = PendingApprovals.fromJson({
      'pending_charities': 2,
      'pending_charity_accounts': 1,
      'pending_charity_profiles': 1,
      'pending_help_requests': 3,
      'pending_campaigns': 4,
      'total_pending_approvals': 9,
    });

    expect(overview.totalUsers, 48);
    expect(overview.totalDonationAmount, 125000.50);
    expect(overview.openFraudAlerts, 4);
    expect(pending.pendingCampaigns, 4);
    expect(pending.totalPendingApprovals, 9);
  });

  test('maps fraud and audit records with safe action helpers', () {
    final alert = FraudAlertRecord.fromJson({
      'id': 15,
      'alert_type': 'LARGE_DONATION',
      'severity': 'HIGH',
      'status': 'REVIEWED',
      'title': 'Large donation detected',
      'description': 'A donation crossed the review threshold.',
      'risk_score': 80,
      'user_email': 'donor@example.com',
      'transaction_id': 'txn_15',
      'donation_amount': '60000',
      'created_at': '2026-12-09T10:00:00Z',
    });
    final log = AuditLogRecord.fromJson({
      'id': 22,
      'actor_email': 'admin@example.com',
      'action_type': 'CAMPAIGN_APPROVED',
      'action_label': 'Campaign Approved',
      'severity': 'MEDIUM',
      'severity_label': 'Medium',
      'target_model': 'CharityCampaign',
      'target_id': '3',
      'message': 'Campaign was approved.',
      'metadata': {'campaign_id': 3},
      'created_at': '2026-12-09T11:00:00Z',
    });

    expect(alert.canReview, isFalse);
    expect(alert.canResolve, isTrue);
    expect(alert.donationAmount, 60000);
    expect(log.actionLabel, 'Campaign Approved');
    expect(log.metadata['campaign_id'], 3);
  });

  test('maps campaign content reports and moderation state helpers', () {
    final report = CampaignContentReport.fromJson({
      'id': 31,
      'campaign': 9,
      'campaign_title': 'Community water point',
      'charity_name': 'Hope Foundation',
      'reporter_email': 'reviewer@example.com',
      'reason': 'MISLEADING',
      'details': 'The campaign target needs clarification.',
      'status': 'UNDER_REVIEW',
      'reviewer_note': '',
      'created_at': '2026-12-12T10:00:00Z',
    });

    expect(report.campaignId, 9);
    expect(report.reporterEmail, 'reviewer@example.com');
    expect(report.isOpen, isTrue);
    expect(report.isFinal, isFalse);
  });

  test('maps media takedown requests and final state', () {
    final request = MediaTakedownRequest.fromJson({
      'id': 12,
      'attachment': 8,
      'attachment_type': 'PHOTO',
      'attachment_caption': 'Delivery photo',
      'campaign_id': 4,
      'campaign_title': 'School kits',
      'charity_name': 'Hope Foundation',
      'requester_email': 'beneficiary@example.com',
      'reason': 'The beneficiary withdrew photo consent.',
      'status': 'REMOVED',
      'reviewer_note': 'Removed after verification.',
    });

    expect(request.attachmentId, 8);
    expect(request.requesterEmail, 'beneficiary@example.com');
    expect(request.isFinal, isTrue);
  });

  test('maps notification templates and delivery analytics', () {
    final template = NotificationTemplate.fromJson({
      'id': 14,
      'notification_type': 'DONATION_SUCCESSFUL',
      'notification_type_label': 'Donation Successful',
      'title_template': 'Thank you {recipient_email}',
      'message_template': 'Donation {donation_id} is verified.',
      'is_active': true,
      'updated_by_email': 'admin@example.com',
    });
    final analytics = NotificationDeliveryAnalytics.fromJson({
      'days': 30,
      'total_deliveries': 12,
      'sent_count': 9,
      'sent_rate_percent': 75,
      'status_counts': {'SENT': 9, 'FAILED': 3},
      'by_notification_type': [
        {
          'notification_type': 'DONATION_SUCCESSFUL',
          'count': 12,
          'sent': 9,
          'failed': 3,
        },
      ],
    });

    expect(template.notificationTypeLabel, 'Donation Successful');
    expect(template.isActive, isTrue);
    expect(analytics.sentRatePercent, 75);
    expect(analytics.byType.single.failed, 3);
  });

  test('maps analytics trends and grouped breakdowns', () {
    final data = AnalyticsData.fromJson({
      'overview': {
        'total_users': 10,
        'active_users': 9,
        'blocked_users': 1,
        'total_charities': 2,
        'approved_charities': 1,
        'total_campaigns': 3,
        'active_campaigns': 2,
        'total_help_requests': 4,
        'pending_help_requests': 1,
        'verified_help_requests': 2,
        'total_donations': 5,
        'total_donation_amount': '1000',
        'pending_donations': 0,
        'failed_donations': 1,
        'donation_success_rate': 83.3,
        'campaign_goal_amount': '5000',
        'campaign_collected_amount': '2500',
        'open_fraud_alerts': 1,
      },
      'breakdowns': {
        'users_by_role': [
          {'label': 'Normal Users', 'value': 8},
        ],
      },
      'trends': {
        'period_days': 7,
        'daily_donations': [
          {
            'date': '2026-12-09',
            'label': '09 Dec',
            'count': 2,
            'amount': '500',
          },
        ],
      },
      'audit': {'total_logs': 20},
    });

    expect(data.periodDays, 7);
    expect(data.dailyDonations.single.amount, 500);
    expect(data.breakdowns['users_by_role']!.single.value, 8);
    expect(data.auditValue('total_logs'), 20);
  });

  test('maps configurable fraud rules, case notes, and appeals', () {
    final alert = FraudAlertRecord.fromJson({
      'id': 4,
      'alert_type': 'LARGE_DONATION',
      'title': 'Large donation',
      'description': 'Review source.',
      'case_notes': [
        {
          'id': 7,
          'author_email': 'reviewer@example.com',
          'note': 'Bank statement checked.',
          'is_internal': true,
        },
      ],
      'appeals': [
        {
          'id': 8,
          'submitted_by_email': 'donor@example.com',
          'reason': 'This was a personal gift.',
          'status': 'SUBMITTED',
          'response': '',
        },
      ],
    });
    final rule = FraudRuleRecord.fromJson({
      'id': 9,
      'rule_code': 'LARGE_DONATION',
      'name': 'Large donation',
      'alert_type': 'LARGE_DONATION',
      'enabled': true,
      'amount_threshold': '50000.00',
      'lookback_hours': 24,
      'lookback_minutes': 10,
      'severity': 'HIGH',
      'risk_score': 80,
    });

    expect(alert.caseNotes.single.note, 'Bank statement checked.');
    expect(alert.appeals.single.canReview, isTrue);
    expect(rule.enabled, isTrue);
    expect(rule.amountThreshold, 50000);
    expect(rule.riskScore, 80);
  });

  test('maps operational health checks, metrics, thresholds, and alerts', () {
    final health = OperationalHealthData.fromJson({
      'checked_at': '2026-12-14T10:00:00Z',
      'overall': 'DEGRADED',
      'checks': [
        {
          'key': 'database',
          'label': 'Database',
          'status': 'PASS',
          'detail': 'Database query succeeded.',
        },
        {
          'key': 'storage',
          'label': 'Object storage',
          'status': 'FAIL',
          'detail': 'Healthcheck object is missing.',
        },
      ],
      'metrics': {'pending_approvals': 4},
      'thresholds': {'pending_approvals': 3},
      'alerts': [
        {
          'code': 'PENDING_APPROVALS_BACKLOG',
          'title': 'Approval backlog is above threshold.',
          'severity': 'MEDIUM',
          'metric': 'pending_approvals',
          'value': 4,
          'threshold': 3,
        },
      ],
    });

    expect(health.overall, 'DEGRADED');
    expect(health.checks.where((check) => check.isFail), hasLength(1));
    expect(health.metric('pending_approvals'), 4);
    expect(health.alerts.single.severity, 'MEDIUM');
  });
}
