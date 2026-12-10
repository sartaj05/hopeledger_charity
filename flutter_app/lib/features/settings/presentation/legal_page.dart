import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';

const _privacyContactEmail = String.fromEnvironment(
  'PRIVACY_CONTACT_EMAIL',
  defaultValue: 'privacy@hopeledger.local',
);
const _grievanceContactEmail = String.fromEnvironment(
  'GRIEVANCE_CONTACT_EMAIL',
  defaultValue: 'grievance@hopeledger.local',
);
const _legalLastUpdated = String.fromEnvironment(
  'LEGAL_LAST_UPDATED',
  defaultValue: '10 December 2026',
);

class LegalPage extends ConsumerWidget {
  const LegalPage({required this.slug, super.key});

  final String slug;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final fallback = _documents[slug] ?? _documents['privacy']!;
    return FutureBuilder<_LegalDocument?>(
      future: _loadPublished(ref, slug),
      builder: (context, snapshot) {
        final document = snapshot.data ?? fallback;
        return Scaffold(
          appBar: AppBar(title: Text(document.title)),
          body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
        children: [
          Text('HopeLedger · India', style: TextStyle(color: Theme.of(context).colorScheme.primary, fontWeight: FontWeight.w800, letterSpacing: 1.2)),
          const SizedBox(height: 8),
          Text('Last updated: ${document.version.isEmpty ? _legalLastUpdated : document.version}', style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 24),
          Text(document.intro, style: Theme.of(context).textTheme.bodyLarge?.copyWith(height: 1.55)),
          const SizedBox(height: 24),
          ...document.sections.map((section) => Padding(
            padding: const EdgeInsets.only(bottom: 22),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(section.heading, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
              const SizedBox(height: 8),
              Text(section.body, style: Theme.of(context).textTheme.bodyMedium?.copyWith(height: 1.55)),
            ]),
          )),
          Card(color: Colors.amber.shade50, child: Padding(padding: const EdgeInsets.all(16), child: Text('This operational notice must be reviewed and finalized by HopeLedger’s Indian legal, tax, and compliance advisers before live launch.', style: TextStyle(color: Colors.amber.shade900, height: 1.5)))),
        ],
          ),
        );
      },
    );
  }
}

class _LegalDocument {
  const _LegalDocument(this.title, this.intro, this.sections, {this.version = ''});

  factory _LegalDocument.fromJson(Map<String, dynamic> json) {
    final sections = json['sections'] is List
        ? (json['sections'] as List)
            .whereType<Map>()
            .map((section) => _LegalSection(
                  '${section['heading'] ?? ''}',
                  '${section['body'] ?? ''}',
                ))
            .where((section) => section.heading.isNotEmpty && section.body.isNotEmpty)
            .toList()
        : <_LegalSection>[];
    return _LegalDocument(
      '${json['title'] ?? 'Legal document'}',
      '${json['summary'] ?? ''}',
      sections,
      version: '${json['version'] ?? ''}',
    );
  }

  final String title;
  final String intro;
  final List<_LegalSection> sections;
  final String version;
}

class _LegalSection {
  const _LegalSection(this.heading, this.body);
  final String heading;
  final String body;
}

const _documents = <String, _LegalDocument>{
  'privacy': _LegalDocument('Privacy notice', 'HopeLedger uses personal data to provide verified charity and donation services, protect users, maintain transaction records, and respond to rights requests.', [
    _LegalSection('Data we use', 'Account, contact, identity, donation, payment, support, device, and audit information.'),
    _LegalSection('Why we use it', 'Account security, charity verification, payment processing, receipts, fraud prevention, consent-based public-ledger publication, and legal recordkeeping.'),
    _LegalSection('Your choices', 'Use the data-rights page to request access, export, correction, deletion, consent withdrawal, or a privacy complaint.'),
    _LegalSection('Retention and contact', 'Required records may be retained for legal and operational purposes. Privacy: $_privacyContactEmail. Grievance: $_grievanceContactEmail.'),
  ]),
  'terms': _LegalDocument('Terms of use', 'HopeLedger is a technology platform for verified charity information, donation workflows, and transparency records.', [
    _LegalSection('Account use', 'Provide accurate information, protect your credentials, and do not use the service unlawfully or fraudulently.'),
    _LegalSection('Charity responsibility', 'Each receiving charity remains responsible for registration, payment-provider relationships, use of funds, and applicable tax obligations.'),
    _LegalSection('Payment records', 'A payment is successful only after gateway verification. Public-ledger publication requires donor opt-in.'),
  ]),
  'refunds': _LegalDocument('Refund policy', 'Refunds are handled through the payment provider and receiving charity’s approved process.', [
    _LegalSection('Request a refund', 'Use the donation transaction ID and contact support. Never share card, UPI, or password secrets.'),
    _LegalSection('Processing', 'The platform may coordinate with the receiving charity or payment provider before a refund is confirmed.'),
    _LegalSection('Contact', 'Refund and grievance support: $_grievanceContactEmail.'),
  ]),
  'grievance': _LegalDocument('Grievance redressal', 'Report payment, charity, privacy, safety, accessibility, or beneficiary-consent concerns through support or the grievance contact.', [
    _LegalSection('What to include', 'Provide the transaction or campaign reference, dates, a clear description, and the outcome requested.'),
    _LegalSection('Review', 'The support team may request information and route the matter to the receiving charity or payment provider.'),
    _LegalSection('Contact', 'Grievance officer: $_grievanceContactEmail. Privacy: $_privacyContactEmail.'),
  ]),
};

Future<_LegalDocument?> _loadPublished(WidgetRef ref, String slug) async {
  try {
    final response = await ref.read(apiClientProvider).dio.get('/accounts/legal/$slug/');
    if (response.data is Map) {
      return _LegalDocument.fromJson(
        (response.data as Map).map((key, value) => MapEntry('$key', value)),
      );
    }
  } catch (_) {
    return null;
  }
  return null;
}
