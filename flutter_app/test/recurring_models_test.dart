import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/donations/data/recurring_models.dart';

void main() {
  test('maps recurring donation lifecycle fields and management helpers', () {
    final donation = RecurringDonation.fromJson({
      'id': 42,
      'donation_type': 'CAMPAIGN',
      'target_name': 'Clean water campaign',
      'amount': '250.00',
      'frequency': 'MONTHLY',
      'frequency_label': 'Monthly',
      'status': 'ACTIVE',
      'status_label': 'Active',
      'next_charge_at': '2027-01-09T00:00:00Z',
      'last_charge_at': '2026-12-09T00:00:00Z',
      'authorized_at': '2026-12-09T00:00:00Z',
      'successful_charge_count': 1,
      'failed_charge_count': 0,
      'created_at': '2026-12-09T00:00:00Z',
    });

    expect(donation.id, 42);
    expect(donation.targetName, 'Clean water campaign');
    expect(donation.amount, 250);
    expect(donation.isActive, isTrue);
    expect(donation.isPaused, isFalse);
    expect(donation.successfulChargeCount, 1);
  });

  test('maps Razorpay subscription authorization response', () {
    final subscription = RazorpaySubscription.fromJson({
      'key_id': 'test-key',
      'subscription': {'id': 'sub_123', 'status': 'created'},
      'recurring_donation': {
        'id': 7,
        'target_name': 'Medical campaign',
        'amount': '500',
        'frequency': 'YEARLY',
        'frequency_label': 'Yearly',
        'status': 'PENDING',
        'status_label': 'Pending authorization',
      },
    });

    expect(subscription.recurringDonationId, 7);
    expect(subscription.subscriptionId, 'sub_123');
    expect(subscription.isValid, isTrue);
    expect(subscription.frequencyLabel, 'Yearly');
  });
}
