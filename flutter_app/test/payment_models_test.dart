import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/payments/data/payment_models.dart';

void main() {
  test('maps a Razorpay order returned by the backend', () {
    final order = RazorpayOrder.fromJson({
      'key_id': 'rzp_test_123',
      'order': {
        'id': 'order_123',
        'amount': 125050,
        'currency': 'INR',
        'receipt': 'HL-123',
      },
      'donation': {'id': 42, 'transaction_id': 'HLTX-123'},
    });

    expect(order.isValid, isTrue);
    expect(order.donationId, 42);
    expect(order.amountInMinorUnits, 125050);
    expect(order.currency, 'INR');
  });

  test('recognises a verified successful donation receipt', () {
    final receipt = DonationPaymentReceipt.fromJson({
      'donation': {
        'id': 42,
        'transaction_id': 'HLTX-123',
        'status': 'SUCCESS',
        'amount': '1250.50',
      },
    });

    expect(receipt.isSuccessful, isTrue);
    expect(receipt.amount, 1250.50);
  });
}
