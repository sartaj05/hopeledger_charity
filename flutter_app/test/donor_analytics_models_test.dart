import 'package:flutter_test/flutter_test.dart';

import 'package:hopeledger_app/features/donor/data/donor_analytics_models.dart';

void main() {
  test('maps donor analytics overview, trends, destinations, and receipts', () {
    final data = DonorAnalyticsData.fromJson({
      'period_days': 365,
      'period_start': '2026-01-01',
      'overview': {
        'successful_count': 3,
        'successful_amount': '450.00',
        'average_amount': '150.00',
        'refunded_amount': '25.00',
      },
      'monthly_trend': [
        {
          'month': '2026-01-01',
          'label': 'Jan 2026',
          'count': 2,
          'amount': '300.00',
        },
      ],
      'donation_mix': [
        {'type': 'CHARITY', 'label': 'Charity', 'count': 3, 'amount': '450.00'},
      ],
      'top_destinations': [
        {
          'type': 'CHARITY',
          'id': 7,
          'name': 'Hope Charity',
          'count': 3,
          'amount': '450.00',
        },
      ],
      'giving_streak': {
        'current_months': 2,
        'best_months': 4,
        'active_months': 4,
      },
      'receipt_summary': {'issued': 3, 'sent': 2, 'pending': 1, 'failed': 0},
    });

    expect(data.periodDays, 365);
    expect(data.overview.successfulAmount, 450);
    expect(data.monthlyTrend.single.count, 2);
    expect(data.topDestinations.single.id, 7);
    expect(data.givingStreak.bestMonths, 4);
    expect(data.receiptSummary.sent, 2);
  });
}
