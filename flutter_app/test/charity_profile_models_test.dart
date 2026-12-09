import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/charities/data/charity_models.dart';

void main() {
  test('maps charity profile approval and KYC fields', () {
    final profile = CharityProfile.fromJson({
      'id': 8,
      'organization_name': 'Hope Foundation',
      'registration_number': 'NGO-2026-8',
      'pan_number': 'ABCDE1234F',
      'ngo_darpan_id': 'DARPAN-8',
      'tax_approval_number': '80G-8',
      'contact_person_name': 'Asha Rao',
      'contact_email': 'asha@example.org',
      'contact_phone': '9876543210',
      'address': '12 Hope Street',
      'city': 'Pune',
      'state': 'Maharashtra',
      'pincode': '411001',
      'mission': 'Education support',
      'website': 'https://example.org',
      'verification_status': 'APPROVED',
      'is_verified': true,
      'is_blocked': false,
      'total_received_amount': '25000.00',
      'approved_at': '2026-12-09T10:00:00Z',
    });

    expect(profile.organizationName, 'Hope Foundation');
    expect(profile.panNumber, 'ABCDE1234F');
    expect(profile.verificationStatus, 'APPROVED');
    expect(profile.canReceiveDonations, isTrue);
    expect(profile.approvedAt, isNotNull);
  });

  test('does not mark pending or blocked profiles as donation-ready', () {
    final profile = CharityProfile.fromJson({
      'organization_name': 'Pending Foundation',
      'verification_status': 'PENDING',
      'is_verified': false,
      'is_blocked': false,
    });

    expect(profile.canReceiveDonations, isFalse);
  });
}
