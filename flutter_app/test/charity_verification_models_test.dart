import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/charities/data/charity_models.dart';

void main() {
  test('maps verification document review status and reviewer note', () {
    final document = CharityVerificationDocument.fromJson({
      'id': 12,
      'charity': 8,
      'document_type': 'REGISTRATION_CERTIFICATE',
      'title': 'Registration certificate',
      'download_url':
          'https://api.example.org/api/charities/verification-documents/12/download/',
      'uploaded_by': 8,
      'review_status': 'REJECTED',
      'reviewed_by': 2,
      'reviewed_at': '2026-12-09T11:00:00Z',
      'rejection_reason': 'Upload a clearer scan.',
      'created_at': '2026-12-09T10:00:00Z',
    });

    expect(document.charityId, 8);
    expect(document.documentTypeLabel, 'Registration certificate');
    expect(document.reviewStatus, 'REJECTED');
    expect(document.rejectionReason, 'Upload a clearer scan.');
    expect(document.reviewedAt, isNotNull);
  });

  test('uses safe defaults for a pending document', () {
    final document = CharityVerificationDocument.fromJson({
      'id': 13,
      'title': 'Bank proof',
      'document_type': 'BANK_PROOF',
    });

    expect(document.documentTypeLabel, 'Bank proof');
    expect(document.reviewStatus, 'PENDING');
    expect(document.rejectionReason, isNull);
  });
}
