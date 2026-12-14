import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/campaigns/data/campaign_models.dart';

void main() {
  test('maps campaign response and derives funding helpers', () {
    final campaign = CampaignSummary.fromJson({
      'id': 21,
      'charity_name': 'Hope Foundation',
      'title': 'School kits for children',
      'description': 'Books and uniforms for 100 children.',
      'goal_amount': '75000.00',
      'collected_amount': '25000.00',
      'progress_percentage': 33,
      'start_date': '2026-12-01',
      'end_date': '2027-02-28',
      'status': 'ACTIVE',
      'is_public': true,
      'created_at': '2026-12-08T10:00:00Z',
    });

    expect(campaign.id, 21);
    expect(campaign.displayCharityName, 'Hope Foundation');
    expect(campaign.progressPercent, 33);
    expect(campaign.remainingAmount, 50000);
    expect(campaign.isActive, isTrue);
    expect(campaign.startDate, isNotNull);
    expect(campaign.endDate, isNotNull);
  });

  test('clamps invalid progress values for a safe progress indicator', () {
    final campaign = CampaignSummary.fromJson({
      'id': 22,
      'title': 'Emergency response',
      'goal_amount': '100',
      'collected_amount': '150',
      'progress_percentage': 145,
      'status': 'ACTIVE',
      'is_public': true,
    });

    expect(campaign.progressPercent, 100);
    expect(campaign.remainingAmount, 0);
  });

  test(
    'maps charity review metadata and keeps editable statuses actionable',
    () {
      final campaign = CampaignSummary.fromJson({
        'id': 23,
        'title': 'Food kits for families',
        'description': 'Monthly food support for families in need.',
        'goal_amount': '50000',
        'collected_amount': '0',
        'progress_percentage': 0,
        'status': 'REJECTED',
        'is_public': false,
        'is_active': false,
        'created_at': '2026-12-08T10:00:00Z',
        'updated_at': '2026-12-09T10:00:00Z',
      });

      expect(campaign.canEdit, isTrue);
      expect(campaign.isActive, isFalse);
      expect(campaign.updatedAt, isNotNull);
    },
  );

  test('does not allow an approved campaign to be edited', () {
    final campaign = CampaignSummary.fromJson({
      'id': 24,
      'title': 'Water access project',
      'description': 'Install a safe community water point.',
      'goal_amount': '90000',
      'collected_amount': '10000',
      'progress_percentage': 11,
      'status': 'ACTIVE',
      'is_public': true,
      'is_active': true,
    });

    expect(campaign.canEdit, isFalse);
    expect(campaign.isActive, isTrue);
  });

  test('maps public impact updates and attachment visibility metadata', () {
    final campaign = CampaignSummary.fromJson({
      'id': 25,
      'title': 'Community clinic',
      'goal_amount': '100000',
      'collected_amount': '40000',
      'progress_percentage': 40,
      'status': 'ACTIVE',
      'is_public': true,
      'share_url': 'https://hopeledger.example/campaigns/25',
      'impact_updates': [
        {
          'id': 4,
          'campaign': 25,
          'title': 'Foundation complete',
          'description': 'The first construction milestone is complete.',
          'milestone_label': 'Construction',
          'milestone_percent': 50,
          'amount_spent': '18000.00',
          'is_published': true,
          'published_at': '2026-12-09T10:00:00Z',
          'attachments': [
            {
              'id': 8,
              'attachment_type': 'PHOTO',
              'caption': 'Site progress',
              'is_public': true,
              'consent_status': 'CONFIRMED',
              'download_url': 'https://example.test/photo.jpg',
            },
          ],
        },
      ],
    });

    expect(campaign.impactUpdates, hasLength(1));
    expect(campaign.impactUpdates.single.amountSpent, 18000);
    expect(campaign.impactUpdates.single.attachments.single.isPhoto, isTrue);
    expect(campaign.impactUpdates.single.attachments.single.isPublic, isTrue);
    expect(
      campaign.impactUpdates.single.attachments.single.consentConfirmed,
      isTrue,
    );
    expect(campaign.shareUrl, 'https://hopeledger.example/campaigns/25');
  });

  test('maps campaign update subscription preferences', () {
    final subscription = CampaignUpdateSubscription.fromJson({
      'campaign_id': 25,
      'campaign_title': 'Community clinic',
      'charity_name': 'Hope Foundation',
      'subscribed': true,
      'notify_push': false,
    });

    expect(subscription.campaignId, 25);
    expect(subscription.subscribed, isTrue);
    expect(subscription.notifyPush, isFalse);
  });
}
