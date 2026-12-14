import 'package:flutter_test/flutter_test.dart';

import 'package:hopeledger_app/features/charities/data/charity_impact_dashboard_models.dart';

void main() {
  test('maps charity impact totals, evidence, and campaign progress', () {
    final data = CharityImpactDashboardData.fromJson({
      'successful_donations': 4,
      'unique_donors': 3,
      'total_received_amount': '1200.00',
      'reported_spend': '800.00',
      'published_updates': 2,
      'milestones_completed': 1,
      'public_photos': 3,
      'expense_proofs': 2,
      'campaigns': [
        {
          'id': 5,
          'title': 'School kits',
          'status': 'ACTIVE',
          'goal_amount': '2000.00',
          'collected_amount': '1200.00',
          'progress_percentage': 60,
          'successful_donations': 4,
          'unique_donors': 3,
          'published_updates': 2,
          'milestones_completed': 1,
          'reported_spend': '800.00',
        },
      ],
    });

    expect(data.totalReceivedAmount, 1200);
    expect(data.uniqueDonors, 3);
    expect(data.publicPhotos, 3);
    expect(data.campaigns.single.progressPercentage, 60);
    expect(data.campaigns.single.reportedSpend, 800);
  });
}
