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
}
