import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/charities/data/charity_models.dart';

void main() {
  test('maps public charity data and derives display helpers', () {
    final charity = CharitySummary.fromJson({
      'id': 11,
      'organization_name': 'Hope For All Foundation',
      'registration_number': 'NGO-110',
      'city': 'Pune',
      'state': 'Maharashtra',
      'mission': 'Education and food support',
      'website': 'https://example.org',
      'verification_status': 'APPROVED',
      'is_verified': true,
      'is_blocked': false,
      'total_received_amount': '12500.50',
      'created_at': '2026-12-08T10:00:00Z',
    });

    expect(charity.id, 11);
    expect(charity.locationLabel, 'Pune, Maharashtra');
    expect(charity.initials, 'HF');
    expect(charity.isVerified, isTrue);
    expect(charity.totalReceivedAmount, 12500.5);
    expect(charity.createdAt, isNotNull);
  });
}
