import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/impact/data/impact_models.dart';

void main() {
  test('maps public impact overview and trend aggregates', () {
    final report = ImpactReport.fromJson({
      'period_days': 90,
      'period_start': '2026-09-11',
      'period_end': '2026-12-09',
      'overview': {
        'successful_donations': 18,
        'total_amount': '42500.50',
        'donors_reached': 12,
        'help_requests_supported': 7,
        'help_requests_funded': 3,
        'campaigns_supported': 4,
        'charities_supported': 5,
      },
      'donation_type_breakdown': [
        {
          'label': 'Campaign',
          'type': 'CAMPAIGN',
          'count': 10,
          'amount': '30000',
        },
      ],
      'category_breakdown': [
        {
          'label': 'Medical',
          'category': 'MEDICAL',
          'count': 4,
          'amount': '8000',
        },
      ],
      'monthly_trend': [
        {
          'month': '2026-12-01',
          'label': 'Dec 2026',
          'count': 8,
          'amount': '22500.25',
        },
      ],
    });

    expect(report.periodDays, 90);
    expect(report.overview.totalAmount, 42500.50);
    expect(report.overview.helpRequestsFunded, 3);
    expect(report.donationTypeBreakdown.single.amount, 30000);
    expect(report.categoryBreakdown.single.label, 'Medical');
    expect(report.monthlyTrend.single.count, 8);
  });
}
