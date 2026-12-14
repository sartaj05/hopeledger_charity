import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/campaigns/data/campaign_models.dart';
import 'package:hopeledger_app/features/charities/data/charity_models.dart';
import 'package:hopeledger_app/features/donor/data/donor_dashboard_models.dart';

void main() {
  test('maps paginated campaign discovery metadata', () {
    final page = CampaignPageData.fromJson({
      'count': 11,
      'next': 'https://api.example.test/campaigns/?page=2',
      'previous': null,
      'results': [
        {
          'id': 7,
          'title': 'School kits',
          'goal_amount': '10000',
          'collected_amount': '2500',
          'progress_percentage': 25,
          'status': 'ACTIVE',
          'is_public': true,
        },
      ],
    });

    expect(page.totalCount, 11);
    expect(page.campaigns.single.title, 'School kits');
    expect(page.hasNext, isTrue);
    expect(page.hasPrevious, isFalse);
  });

  test('maps paginated charity and help-request discovery metadata', () {
    final charityPage = CharityPageData.fromJson({
      'count': 1,
      'next': null,
      'previous': null,
      'results': [
        {
          'id': 4,
          'organization_name': 'Learning Bridge',
          'registration_number': 'NGO-4',
          'state': 'Uttar Pradesh',
          'is_verified': true,
        },
      ],
    });
    final requestPage = HelpRequestPageData.fromJson({
      'count': 1,
      'next': null,
      'previous': 'https://api.example.test/requests/?page=1',
      'results': [
        {
          'id': 9,
          'title': 'Medical support',
          'required_amount': '12000',
          'received_amount': '1000',
          'verification_status': 'VERIFIED',
          'is_urgent': true,
        },
      ],
    });

    expect(charityPage.charities.single.organizationName, 'Learning Bridge');
    expect(requestPage.requests.single.isUrgent, isTrue);
    expect(requestPage.hasPrevious, isTrue);
  });
}
