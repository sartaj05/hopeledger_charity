import 'package:flutter_test/flutter_test.dart';

import 'package:hopeledger_app/features/admin/data/admin_models.dart';

void main() {
  test('maps composite risk profiles and settlement holds', () {
    final data = FraudRiskProfileListData.fromJson({
      'current_list_count': 1,
      'results': [
        {
          'id': 4,
          'donor': 12,
          'donor_email': 'donor@example.com',
          'username': 'donor',
          'risk_score': 100,
          'risk_band': 'CRITICAL',
          'status': 'HOLD',
          'active_signal_count': 2,
          'signal_summary': [
            {'alert_type': 'LARGE_DONATION', 'risk_score': 80},
          ],
          'last_scanned_at': '2026-12-14T10:00:00Z',
          'active_holds': [
            {
              'id': 8,
              'donation': 22,
              'transaction_id': 'DON-22',
              'donor_email': 'donor@example.com',
              'risk_profile': 4,
              'risk_score': 100,
              'reason': 'Composite risk score exceeded settlement threshold.',
              'status': 'ACTIVE',
              'review_note': '',
              'created_at': '2026-12-14T10:01:00Z',
            },
          ],
        },
      ],
    });

    final profile = data.profiles.single;
    expect(data.currentListCount, 1);
    expect(profile.riskBand, 'CRITICAL');
    expect(profile.requiresReview, isTrue);
    expect(profile.activeHolds.single.isBlocking, isTrue);
    expect(profile.activeHolds.single.transactionId, 'DON-22');
  });
}
