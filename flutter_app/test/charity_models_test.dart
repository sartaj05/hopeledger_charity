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

  test('maps saved charity and favorite state', () {
    final saved = SavedCharity.fromJson({
      'id': 42,
      'is_favorite': true,
      'created_at': '2026-12-09T10:00:00Z',
      'charity': {
        'id': 11,
        'organization_name': 'Hope For All Foundation',
        'registration_number': 'NGO-110',
        'city': 'Pune',
        'state': 'Maharashtra',
        'mission': 'Education and food support',
        'website': '',
        'verification_status': 'APPROVED',
        'is_verified': true,
        'is_blocked': false,
        'total_received_amount': '12500.50',
        'is_saved': true,
        'is_favorite': true,
      },
    });

    expect(saved.id, 42);
    expect(saved.charity.organizationName, 'Hope For All Foundation');
    expect(saved.charity.isSaved, isTrue);
    expect(saved.isFavorite, isTrue);
  });
}
