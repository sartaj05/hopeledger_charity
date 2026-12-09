import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/donation_reminder_repository.dart';

class DonationRemindersPage extends ConsumerStatefulWidget {
  const DonationRemindersPage({super.key});

  @override
  ConsumerState<DonationRemindersPage> createState() =>
      _DonationRemindersPageState();
}

class _DonationRemindersPageState extends ConsumerState<DonationRemindersPage> {
  bool _loading = true;
  bool _saving = false;
  bool _enabled = false;
  String _cadence = 'MONTHLY';
  int _reminderDay = 1;
  bool _pushEnabled = true;
  bool _emailEnabled = false;
  String? _error;
  String? _success;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final preference = await ref
          .read(donationReminderRepositoryProvider)
          .load();
      if (!mounted) return;
      setState(() {
        _enabled = preference.enabled;
        _cadence = preference.cadence;
        _reminderDay = preference.reminderDay;
        _pushEnabled = preference.pushEnabled;
        _emailEnabled = preference.emailEnabled;
        _loading = false;
      });
    } on DonationReminderFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _save() async {
    setState(() {
      _saving = true;
      _error = null;
      _success = null;
    });
    try {
      await ref
          .read(donationReminderRepositoryProvider)
          .update(
            enabled: _enabled,
            cadence: _cadence,
            reminderDay: _reminderDay,
            pushEnabled: _pushEnabled,
            emailEnabled: _emailEnabled,
          );
      if (!mounted) return;
      setState(() {
        _saving = false;
        _success = 'Donation reminder preferences saved.';
      });
    } on DonationReminderFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Donation reminders'),
        actions: [
          IconButton(
            tooltip: 'Reload reminder preferences',
            onPressed: _saving ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 760),
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(22),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          'Choose when HopeLedger should remind you about giving.',
                          style: Theme.of(context).textTheme.titleLarge
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Reminders are optional and can be changed or disabled at any time.',
                          style: TextStyle(color: Colors.blueGrey.shade700),
                        ),
                        const SizedBox(height: 18),
                        SwitchListTile.adaptive(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('Enable donation reminders'),
                          subtitle: const Text(
                            'Create a scheduled reminder notification for your account.',
                          ),
                          value: _enabled,
                          onChanged: (value) =>
                              setState(() => _enabled = value),
                        ),
                        const SizedBox(height: 12),
                        DropdownButtonFormField<String>(
                          initialValue: _cadence,
                          decoration: const InputDecoration(
                            labelText: 'Reminder frequency',
                            border: OutlineInputBorder(),
                          ),
                          items: const [
                            DropdownMenuItem(
                              value: 'MONTHLY',
                              child: Text('Monthly'),
                            ),
                            DropdownMenuItem(
                              value: 'QUARTERLY',
                              child: Text('Quarterly'),
                            ),
                            DropdownMenuItem(
                              value: 'YEARLY',
                              child: Text('Yearly'),
                            ),
                          ],
                          onChanged: (value) {
                            if (value != null) setState(() => _cadence = value);
                          },
                        ),
                        const SizedBox(height: 14),
                        DropdownButtonFormField<int>(
                          initialValue: _reminderDay,
                          decoration: const InputDecoration(
                            labelText: 'Day of month',
                            border: OutlineInputBorder(),
                          ),
                          items: [
                            for (var day = 1; day <= 28; day++)
                              DropdownMenuItem(value: day, child: Text('$day')),
                          ],
                          onChanged: (value) {
                            if (value != null) {
                              setState(() => _reminderDay = value);
                            }
                          },
                        ),
                        const SizedBox(height: 14),
                        const Divider(),
                        SwitchListTile.adaptive(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('Push notification'),
                          subtitle: const Text(
                            'Use registered phone or web devices when available.',
                          ),
                          value: _pushEnabled,
                          onChanged: (value) =>
                              setState(() => _pushEnabled = value),
                        ),
                        SwitchListTile.adaptive(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('Email reminder'),
                          subtitle: const Text(
                            'Send a reminder to your account email address.',
                          ),
                          value: _emailEnabled,
                          onChanged: (value) =>
                              setState(() => _emailEnabled = value),
                        ),
                        if (_success != null) ...[
                          const SizedBox(height: 12),
                          Text(
                            _success!,
                            style: TextStyle(color: Colors.green.shade700),
                          ),
                        ],
                        if (_error != null) ...[
                          const SizedBox(height: 12),
                          Text(
                            _error!,
                            style: TextStyle(color: Colors.red.shade700),
                          ),
                        ],
                        const SizedBox(height: 18),
                        Align(
                          alignment: Alignment.centerLeft,
                          child: FilledButton.icon(
                            onPressed: _saving ? null : _save,
                            icon: _saving
                                ? const SizedBox(
                                    width: 18,
                                    height: 18,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Icon(Icons.save_outlined),
                            label: const Text('Save preferences'),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
