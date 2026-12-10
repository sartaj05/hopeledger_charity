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
    setState(() { _saving = true; _error = null; _success = null; });
    try {
      await ref.read(apiClientProvider).dio.patch('/accounts/privacy/', data: {
        'default_donation_anonymous': _settings['default_donation_anonymous'] == true,
        'marketing_opt_in': _settings['marketing_opt_in'] == true,
        'accept_current_policy': true,
      });
      if (!mounted) return;
      setState(() { _saving = false; _success = 'Privacy preferences saved.'; });
    } catch (_) {
      if (!mounted) return;
      setState(() { _saving = false; _error = 'Unable to save privacy preferences.'; });
    }
  }

  Future<void> _submitRequest() async {
    setState(() { _saving = true; _error = null; _success = null; });
    try {
      await ref.read(apiClientProvider).dio.post('/accounts/data-rights/', data: {'request_type': _requestType, 'details': _details.trim()});
      if (!mounted) return;
      setState(() { _details = ''; _saving = false; _success = 'Your data-rights request was submitted.'; });
      await _load();
    } catch (_) {
      if (!mounted) return;
      setState(() { _saving = false; _error = 'Unable to submit the data-rights request.'; });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Scaffold(body: Center(child: CircularProgressIndicator()));
    return Scaffold(
      appBar: AppBar(title: const Text('Privacy & data rights')),
      body: ListView(padding: const EdgeInsets.fromLTRB(20, 20, 20, 36), children: [
        if (_success != null) _Banner(text: _success!, success: true),
        if (_error != null) _Banner(text: _error!, success: false),
        _SettingsCard(settings: _settings, saving: _saving, onChanged: (key, value) => setState(() => _settings[key] = value), onSave: _saveSettings),
        const SizedBox(height: 16),
        Card(child: Padding(padding: const EdgeInsets.all(20), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text('Submit a privacy request', style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: 14),
          DropdownButtonFormField<String>(initialValue: _requestType, items: const [
            DropdownMenuItem(value: 'ACCESS', child: Text('Access my data')),
            DropdownMenuItem(value: 'EXPORT', child: Text('Export my data')),
            DropdownMenuItem(value: 'RECTIFICATION', child: Text('Correct my data')),
            DropdownMenuItem(value: 'DELETE_ACCOUNT', child: Text('Request account deletion')),
            DropdownMenuItem(value: 'WITHDRAW_CONSENT', child: Text('Withdraw consent')),
            DropdownMenuItem(value: 'COMPLAINT', child: Text('Privacy complaint')),
          ], onChanged: (value) => setState(() => _requestType = value ?? 'ACCESS')),
          const SizedBox(height: 14),
          TextFormField(maxLines: 4, onChanged: (value) => _details = value, decoration: const InputDecoration(labelText: 'Details')),
          const SizedBox(height: 14),
          FilledButton(onPressed: _saving ? null : _submitRequest, child: const Text('Submit request')),
        ]))),
        const SizedBox(height: 16),
        Card(child: Padding(padding: const EdgeInsets.all(20), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('Request history', style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: 12),
          if (_requests.isEmpty) const Text('No privacy requests yet.') else ..._requests.map((item) => ListTile(contentPadding: EdgeInsets.zero, title: Text('${item['request_type'] ?? 'Request'}'), trailing: Text('${item['status'] ?? 'OPEN'}'))),
        ]))),
      ]),
    );
  }
}

class _SettingsCard extends StatelessWidget {
  const _SettingsCard({required this.settings, required this.saving, required this.onChanged, required this.onSave});
  final Map<String, dynamic> settings;
  final bool saving;
  final void Function(String key, bool value) onChanged;
  final VoidCallback onSave;

  @override
  Widget build(BuildContext context) => Card(child: Padding(padding: const EdgeInsets.all(20), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
    Text('Privacy preferences', style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800)),
    SwitchListTile.adaptive(contentPadding: EdgeInsets.zero, value: settings['default_donation_anonymous'] == true, onChanged: (value) => onChanged('default_donation_anonymous', value), title: const Text('Default new donations to anonymous')),
    SwitchListTile.adaptive(contentPadding: EdgeInsets.zero, value: settings['marketing_opt_in'] == true, onChanged: (value) => onChanged('marketing_opt_in', value), title: const Text('Receive optional marketing updates')),
    FilledButton(onPressed: saving ? null : onSave, child: Text(saving ? 'Saving...' : 'Save preferences')),
  ])));
}

class _Banner extends StatelessWidget {
  const _Banner({required this.text, required this.success});
  final String text;
  final bool success;
  @override
  Widget build(BuildContext context) => Card(color: success ? Colors.blue.shade50 : Colors.red.shade50, child: Padding(padding: const EdgeInsets.all(14), child: Text(text)));
}

Map<String, dynamic> _map(Object? value) => value is Map ? value.map((key, item) => MapEntry('$key', item)) : <String, dynamic>{};

List<Map<String, dynamic>> _list(Object? value) {
  final map = _map(value);
  final items = map['results'] is List ? map['results'] as List : value is List ? value : const <dynamic>[];
  return items.whereType<Map>().map((item) => _map(item)).toList();
}
