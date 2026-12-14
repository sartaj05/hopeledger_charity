import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/donations/data/refund_models.dart';

void main() {
  test('maps refund review state and exposes safe lifecycle helpers', () {
    final refund = RefundRequestSummary.fromJson({
      'id': 4,
      'donation_id': 19,
      'transaction_id': 'HL-19',
      'amount': '750.00',
      'donation_status': 'SUCCESS',
      'reason': 'The donation was submitted twice by mistake.',
      'status': 'CHARITY_APPROVED',
      'charity_review_note': 'Approved for admin review.',
      'admin_review_note': '',
      'created_at': '2026-12-14T10:00:00Z',
      'updated_at': '2026-12-14T11:00:00Z',
    });

    expect(refund.donationId, 19);
    expect(refund.amount, 750);
    expect(refund.isInProgress, isTrue);
    expect(refund.canRequestAgain, isFalse);
    expect(refund.statusLabel, 'Charity approved');
  });

  test('allows a new request after a rejection but not after completion', () {
    final rejected = RefundRequestSummary.fromJson({
      'status': 'ADMIN_REJECTED',
    });
    final completed = RefundRequestSummary.fromJson({'status': 'COMPLETED'});

    expect(rejected.canRequestAgain, isTrue);
    expect(completed.canRequestAgain, isFalse);
  });
}
