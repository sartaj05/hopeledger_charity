import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/donor/data/donor_dashboard_models.dart';

void main() {
  test('computes donor dashboard totals from Django response fields', () {
    final data = DonorDashboardData(
      helpRequests: [
        HelpRequestSummary.fromJson({
          'id': 1,
          'title': 'School fees',
          'verification_status': 'PENDING',
          'required_amount': '1000.00',
          'received_amount': '250.00',
          'remaining_amount': '750.00',
          'funding_percentage': 25,
          'category': 'EDUCATION',
          'city': 'Pune',
          'state': 'Maharashtra',
          'documents': [
            {
              'id': 12,
              'document_type': 'IDENTITY',
              'title': 'Identity proof',
              'is_verified': false,
            },
          ],
          'is_urgent': true,
          'created_at': '2026-12-08T10:00:00Z',
        }),
        HelpRequestSummary.fromJson({
          'id': 2,
          'title': 'Medical support',
          'verification_status': 'VERIFIED',
          'required_amount': 2000,
          'received_amount': 1200,
          'is_urgent': false,
        }),
      ],
      donations: [
        DonationSummary.fromJson({
          'id': 5,
          'transaction_id': 'HL-5',
          'amount': '75.50',
          'status': 'SUCCESS',
          'donation_type': 'CHARITY',
          'charity_name': 'Hope Foundation',
        }),
      ],
      notifications: [
        NotificationSummary.fromJson({
          'id': 7,
          'title': 'Request verified',
          'message': 'Your request was verified.',
          'is_read': false,
        }),
      ],
    );

    expect(data.pendingRequests, 1);
    expect(data.verifiedRequests, 1);
    expect(data.totalDonated, 75.5);
    expect(data.helpRequests.first.remainingAmount, 750);
    expect(data.helpRequests.first.documents.single.title, 'Identity proof');
    expect(data.donations.single.destination, 'Hope Foundation');
    expect(data.notifications.single.isRead, isFalse);
    expect(data.helpRequests.first.fullName, isNull);
  });

  test('maps public help request donation details', () {
    final request = HelpRequestSummary.fromJson({
      'id': 21,
      'full_name': 'Asha Rao',
      'title': 'Medical support',
      'reason': 'Support for a verified treatment plan.',
      'beneficiary_relationship': 'SELF',
      'category': 'MEDICAL',
      'city': 'Pune',
      'state': 'Maharashtra',
      'required_amount': '50000',
      'received_amount': '12500',
      'remaining_amount': '37500',
      'funding_percentage': 25,
      'can_receive_donations': true,
      'is_public': true,
      'verification_status': 'VERIFIED',
    });

    expect(request.fullName, 'Asha Rao');
    expect(request.reason, contains('verified'));
    expect(request.canReceiveDonations, isTrue);
    expect(request.remainingAmount, 37500);
  });

  test('maps donation receipt fields and pending date fallback data', () {
    final donation = DonationSummary.fromJson({
      'id': 17,
      'transaction_id': 'DON-17',
      'amount': '1250.00',
      'status': 'SUCCESS',
      'donation_type': 'CAMPAIGN',
      'receiver_name': 'School kits',
      'receiver_type': 'Charity Campaign',
      'campaign_id': 9,
      'campaign_title': 'School kits',
      'message': 'For the new term',
      'is_anonymous': false,
      'is_public': true,
      'created_at': '2026-12-09T10:00:00Z',
    });

    expect(donation.destination, 'School kits');
    expect(donation.receiverType, 'Charity Campaign');
    expect(donation.campaignId, 9);
    expect(donation.message, 'For the new term');
    expect(donation.receiptAvailable, isTrue);
    expect(donation.donatedAt ?? donation.createdAt, isNotNull);
  });
}
