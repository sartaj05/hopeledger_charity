import 'dart:convert';
import 'dart:typed_data';

import 'package:file_saver/file_saver.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';

class PrivacyRightsPage extends ConsumerStatefulWidget {
  const PrivacyRightsPage({super.key});

  @override
  ConsumerState<PrivacyRightsPage> createState() => _PrivacyRightsPageState();
}

class _PrivacyRightsPageState extends ConsumerState<PrivacyRightsPage> {
  Map<String, dynamic> _settings = <String, dynamic>{};
  List<Map<String, dynamic>> _requests = <Map<String, dynamic>>[];
  String _requestType = 'ACCESS';
  String _details = '';
  bool _loading = true;
  bool _saving = false;
  bool _exporting = false;
  String? _error;
  String? _success;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  Future<void> _load() async {
    try {
      final client = ref.read(apiClientProvider).dio;
      final privacy = await client.get('/accounts/privacy/');
      final rights = await client.get('/accounts/data-rights/');
      if (!mounted) return;
      setState(() {
        _settings = _map(privacy.data);
        _requests = _list(rights.data);
        _loading = false;
        _error = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Unable to load privacy controls. Please try again.';
      });
    }
  }

  Future<void> _saveSettings() async {
    setState(() {
      _saving = true;
      _error = null;
      _success = null;
    });
    try {
      await ref
          .read(apiClientProvider)
          .dio
          .patch(
            '/accounts/privacy/',
            data: {
              'default_donation_anonymous':
                  _settings['default_donation_anonymous'] == true,
              'marketing_opt_in': _settings['marketing_opt_in'] == true,
              'accept_current_policy': true,
            },
          );
      if (!mounted) return;
      setState(() {
        _saving = false;
        _success = 'Privacy preferences saved.';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = 'Unable to save privacy preferences.';
      });
    }
  }

  Future<void> _submitRequest() async {
    if (_requestType == 'DELETE_ACCOUNT') {
      final confirmed = await _confirmDeletion();
      if (!confirmed || !mounted) return;
      if (_details.trim().length < 10) {
        setState(() {
          _error =
              'Please explain the deletion request in at least 10 characters.';
          _success = null;
        });
        return;
      }
    }
    setState(() {
      _saving = true;
      _error = null;
      _success = null;
    });
    try {
      await ref
          .read(apiClientProvider)
          .dio
          .post(
            '/accounts/data-rights/',
            data: {'request_type': _requestType, 'details': _details.trim()},
          );
      if (!mounted) return;
      setState(() {
        _details = '';
        _saving = false;
        _success = 'Your data-rights request was submitted.';
      });
      await _load();
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = 'Unable to submit the data-rights request.';
      });
    }
  }

  Future<void> _downloadExport() async {
    if (_exporting) return;
    setState(() {
      _exporting = true;
      _error = null;
      _success = null;
    });
    try {
      final response = await ref
          .read(apiClientProvider)
          .dio
          .get('/accounts/data-export/');
      final json = const JsonEncoder.withIndent('  ').convert(response.data);
      final bytes = Uint8List.fromList(utf8.encode(json));
      if (bytes.isEmpty) {
        throw const FormatException('Empty export');
      }
      await FileSaver.instance.saveFile(
        name: 'hopeledger-personal-data',
        bytes: bytes,
        fileExtension: 'json',
        mimeType: MimeType.other,
      );
      if (!mounted) return;
      setState(() => _success = 'Your personal data export was downloaded.');
    } catch (_) {
      if (!mounted) return;
      setState(() => _error = 'Unable to download your personal data export.');
    } finally {
      if (mounted) setState(() => _exporting = false);
    }
  }

  Future<bool> _confirmDeletion() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Request account deletion?'),
        content: const Text(
          'This submits a privacy request for review. Required donation, fraud, audit, tax, and legal records may be retained when the law requires it. Your account is not deleted immediately.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Continue'),
          ),
        ],
      ),
    );
    return confirmed == true;
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Privacy & data rights')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
        children: [
          if (_success != null) _Banner(text: _success!, success: true),
          if (_error != null) _Banner(text: _error!, success: false),
          _SettingsCard(
            settings: _settings,
            saving: _saving,
            exporting: _exporting,
            onChanged: (key, value) => setState(() => _settings[key] = value),
            onSave: _saveSettings,
            onExport: _downloadExport,
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    'Submit a privacy request',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 14),
                  DropdownButtonFormField<String>(
                    initialValue: _requestType,
                    items: const [
                      DropdownMenuItem(
                        value: 'ACCESS',
                        child: Text('Access my data'),
                      ),
                      DropdownMenuItem(
                        value: 'EXPORT',
                        child: Text('Export my data'),
                      ),
                      DropdownMenuItem(
                        value: 'RECTIFICATION',
                        child: Text('Correct my data'),
                      ),
                      DropdownMenuItem(
                        value: 'DELETE_ACCOUNT',
                        child: Text('Request account deletion'),
                      ),
                      DropdownMenuItem(
                        value: 'WITHDRAW_CONSENT',
                        child: Text('Withdraw consent'),
                      ),
                      DropdownMenuItem(
                        value: 'COMPLAINT',
                        child: Text('Privacy complaint'),
                      ),
                    ],
                    onChanged: (value) =>
                        setState(() => _requestType = value ?? 'ACCESS'),
                  ),
                  const SizedBox(height: 14),
                  TextFormField(
                    maxLines: 4,
                    onChanged: (value) => _details = value,
                    decoration: const InputDecoration(labelText: 'Details'),
                  ),
                  if (_requestType == 'DELETE_ACCOUNT') ...[
                    const SizedBox(height: 10),
                    Text(
                      'Deletion requests are reviewed. Required legal and financial records may be retained.',
                      style: TextStyle(
                        color: Colors.orange.shade900,
                        height: 1.35,
                      ),
                    ),
                  ],
                  const SizedBox(height: 14),
                  FilledButton(
                    onPressed: _saving ? null : _submitRequest,
                    child: const Text('Submit request'),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Request history',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 12),
                  if (_requests.isEmpty)
                    const Text('No privacy requests yet.')
                  else
                    ..._requests.map(
                      (item) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        title: Text(
                          _requestLabel('${item['request_type'] ?? 'Request'}'),
                        ),
                        subtitle: Text(
                          (item['resolution_notes'] ?? item['details'] ?? '')
                              .toString()
                              .trim(),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                        trailing: _StatusPill(
                          status: '${item['status'] ?? 'OPEN'}',
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SettingsCard extends StatelessWidget {
  const _SettingsCard({
    required this.settings,
    required this.saving,
    required this.exporting,
    required this.onChanged,
    required this.onSave,
    required this.onExport,
  });
  final Map<String, dynamic> settings;
  final bool saving;
  final bool exporting;
  final void Function(String key, bool value) onChanged;
  final VoidCallback onSave;
  final VoidCallback onExport;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Privacy preferences',
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
          ),
          SwitchListTile.adaptive(
            contentPadding: EdgeInsets.zero,
            value: settings['default_donation_anonymous'] == true,
            onChanged: (value) =>
                onChanged('default_donation_anonymous', value),
            title: const Text('Default new donations to anonymous'),
          ),
          SwitchListTile.adaptive(
            contentPadding: EdgeInsets.zero,
            value: settings['marketing_opt_in'] == true,
            onChanged: (value) => onChanged('marketing_opt_in', value),
            title: const Text('Receive optional marketing updates'),
          ),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              FilledButton(
                onPressed: saving ? null : onSave,
                child: Text(saving ? 'Saving...' : 'Save preferences'),
              ),
              OutlinedButton.icon(
                onPressed: exporting ? null : onExport,
                icon: const Icon(Icons.download_outlined),
                label: Text(
                  exporting ? 'Preparing export...' : 'Download my data',
                ),
              ),
            ],
          ),
        ],
      ),
    ),
  );
}

class _StatusPill extends StatelessWidget {
  const _StatusPill({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      'COMPLETED' => Colors.green.shade700,
      'REJECTED' => Colors.red.shade700,
      'IN_PROGRESS' => Colors.blue.shade700,
      _ => Colors.orange.shade800,
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .12),
        borderRadius: BorderRadius.circular(99),
      ),
      child: Text(
        status,
        style: TextStyle(color: color, fontWeight: FontWeight.w800),
      ),
    );
  }
}

class _Banner extends StatelessWidget {
  const _Banner({required this.text, required this.success});
  final String text;
  final bool success;
  @override
  Widget build(BuildContext context) => Card(
    color: success ? Colors.blue.shade50 : Colors.red.shade50,
    child: Padding(padding: const EdgeInsets.all(14), child: Text(text)),
  );
}

Map<String, dynamic> _map(Object? value) => value is Map
    ? value.map((key, item) => MapEntry('$key', item))
    : <String, dynamic>{};

List<Map<String, dynamic>> _list(Object? value) {
  final map = _map(value);
  final items = map['results'] is List
      ? map['results'] as List
      : value is List
      ? value
      : const <dynamic>[];
  return items.whereType<Map>().map((item) => _map(item)).toList();
}

String _requestLabel(String value) => switch (value) {
  'DELETE_ACCOUNT' => 'Account deletion',
  'WITHDRAW_CONSENT' => 'Withdraw consent',
  'RECTIFICATION' => 'Correct my data',
  'EXPORT' => 'Export my data',
  'ACCESS' => 'Access my data',
  'COMPLAINT' => 'Privacy complaint',
  _ => value,
};
