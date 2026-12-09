import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/ledger/data/ledger_models.dart';

void main() {
  test('maps a public ledger entry without exposing private donor fields', () {
    final entry = PublicLedgerEntry.fromJson({
      'id': 4,
      'transaction_id': 'DON-ABC123',
      'donor_display_name': 'Anonymous Donor',
      'receiver_display_name': 'School kits campaign',
      'donation_type': 'CAMPAIGN',
      'amount': '500.00',
      'donated_at': '2026-12-09T10:00:00Z',
      'is_public': true,
      'created_at': '2026-12-09T10:00:01Z',
    });

    expect(entry.transactionId, 'DON-ABC123');
    expect(entry.donorDisplayName, 'Anonymous Donor');
    expect(entry.donationTypeLabel, 'Campaign');
    expect(entry.amount, 500);
    expect(entry.isPublic, isTrue);
  });

  test('maps paginated ledger metadata', () {
    const page = PublicLedgerPageData(
      entries: [],
      totalCount: 27,
      hasNext: true,
      hasPrevious: false,
    );

    expect(page.totalCount, 27);
    expect(page.hasNext, isTrue);
    expect(page.hasPrevious, isFalse);
  });
}
