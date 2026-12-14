import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/charities/data/charity_payout_models.dart';

void main() {
  test('maps charity settlement summary and payout rows', () {
    final report = CharityPayoutReport.fromJson({
      'charity': {
        'id': 7,
        'name': 'Hope Foundation',
        'merchant_account_id': 'acc_123',
        'merchant_status': 'ACTIVE',
      },
      'fee_percent': '2.00',
      'summary': {
        'records': 2,
        'gross_amount': '1500.00',
        'fees': '30.00',
        'refunds': '100.00',
        'settled_amount': '1370.00',
        'pending_amount': '0.00',
      },
      'results': [
        {
          'donation_id': 11,
          'transaction_id': 'HL-11',
          'donation_date': '2026-12-14T10:00:00Z',
          'donation_type': 'CAMPAIGN',
          'campaign_title': 'School kits',
          'gross_amount': '1500.00',
          'gateway_fee': '15.00',
          'platform_fee': '15.00',
          'total_fees': '30.00',
          'refund_amount': '0.00',
          'transfer_amount': '1470.00',
          'merchant_name': 'Hope Foundation',
          'merchant_account_id': 'acc_123',
          'payment_id': 'pay_11',
          'transfer_count': 1,
          'settlement_status': 'SETTLED',
        },
      ],
    });

    expect(report.charity.isOnboarded, isTrue);
    expect(report.summary.grossAmount, 1500);
    expect(report.results.single.purpose, 'School kits');
    expect(report.results.single.isSettled, isTrue);
    expect(report.results.single.transferCount, 1);
  });
}
