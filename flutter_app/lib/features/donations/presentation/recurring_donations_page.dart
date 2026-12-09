import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../data/recurring_models.dart';
import '../data/recurring_repository.dart';

class RecurringDonationsPage extends ConsumerStatefulWidget {
  const RecurringDonationsPage({super.key});

  @override
  ConsumerState<RecurringDonationsPage> createState() =>
      _RecurringDonationsPageState();
}

class _RecurringDonationsPageState
    extends ConsumerState<RecurringDonationsPage> {
  List<RecurringDonation> _donations = const [];
  String? _error;
  String? _success;
  int? _busyId;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadDonations);
  }

  Future<void> _loadDonations() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final donations = await ref
          .read(recurringDonationRepositoryProvider)
          .loadDonations();
      if (!mounted) return;
      setState(() {
        _donations = donations;
        _loading = false;
      });
    } on RecurringDonationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _changeStatus(RecurringDonation donation, String action) async {
    if (_busyId != null) return;
    if (action == 'cancel') {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Cancel recurring donation?'),
          content: Text(
            'Future ${donation.frequencyLabel.toLowerCase()} contributions to ${donation.targetName} will stop.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(false),
              child: const Text('Keep it'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(context).pop(true),
              child: const Text('Cancel schedule'),
            ),
          ],
        ),
      );
      if (confirmed != true) return;
    }

    setState(() {
      _busyId = donation.id;
      _error = null;
      _success = null;
    });
    try {
      final repository = ref.read(recurringDonationRepositoryProvider);
      final updated = switch (action) {
        'pause' => await repository.pause(donation.id),
        'resume' => await repository.resume(donation.id),
        _ => await repository.cancel(donation.id),
      };
      if (!mounted) return;
      setState(() {
        _donations = [
          for (final item in _donations)
            if (item.id == updated.id) updated else item,
        ];
        _busyId = null;
        _success = 'Recurring donation ${updated.statusLabel.toLowerCase()}.';
      });
    } on RecurringDonationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _busyId = null;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Recurring donations'),
        actions: [
          IconButton(
            tooltip: 'Refresh recurring donations',
            onPressed: _loading ? null : _loadDonations,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadDonations,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 840),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Keep your support going',
                      style: Theme.of(context).textTheme.headlineMedium
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Review, pause, resume, or cancel the recurring donations you have authorized through Razorpay.',
                      style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      _Banner(message: _error!, isError: true),
                    ],
                    if (_success != null) ...[
                      const SizedBox(height: 16),
                      _Banner(message: _success!, isError: false),
                    ],
                    const SizedBox(height: 20),
                    if (_loading && _donations.isEmpty)
                      const Padding(
                        padding: EdgeInsets.all(44),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (_donations.isEmpty)
                      const _EmptyRecurringState()
                    else
                      for (final donation in _donations) ...[
                        _RecurringDonationCard(
                          donation: donation,
                          busy: _busyId == donation.id,
                          onAction: (action) => _changeStatus(donation, action),
                        ),
                        if (donation != _donations.last)
                          const SizedBox(height: 14),
                      ],
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _RecurringDonationCard extends StatelessWidget {
  const _RecurringDonationCard({
    required this.donation,
    required this.busy,
    required this.onAction,
  });

  final RecurringDonation donation;
  final bool busy;
  final ValueChanged<String> onAction;

  @override
  Widget build(BuildContext context) {
    final canManage = !donation.isPending && !donation.isInactive;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Text(
                    donation.targetName,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                _StatusChip(donation: donation),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              'INR ${donation.amount.toStringAsFixed(2)} · ${donation.frequencyLabel}',
              style: const TextStyle(
                color: AppTheme.primary,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              '${donation.successfulChargeCount} successful charge${donation.successfulChargeCount == 1 ? '' : 's'}${donation.nextChargeAt == null ? '' : ' · next charge ${_date(donation.nextChargeAt)}'}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            if (donation.isPending) ...[
              const SizedBox(height: 12),
              const Text(
                'Authorization is waiting for confirmation. Complete the Razorpay checkout from the campaign page.',
              ),
            ],
            if (canManage) ...[
              const SizedBox(height: 14),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  if (donation.isActive)
                    OutlinedButton.icon(
                      onPressed: busy ? null : () => onAction('pause'),
                      icon: const Icon(Icons.pause_circle_outline),
                      label: const Text('Pause'),
                    ),
                  if (donation.isPaused)
                    FilledButton.tonalIcon(
                      onPressed: busy ? null : () => onAction('resume'),
                      icon: const Icon(Icons.play_circle_outline),
                      label: const Text('Resume'),
                    ),
                  OutlinedButton.icon(
                    onPressed: busy ? null : () => onAction('cancel'),
                    icon: busy
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.cancel_outlined),
                    label: const Text('Cancel'),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({required this.donation});

  final RecurringDonation donation;

  @override
  Widget build(BuildContext context) {
    final active = donation.isActive;
    final color = active
        ? Theme.of(context).colorScheme.primaryContainer
        : Theme.of(context).colorScheme.surfaceContainerHighest;
    return Semantics(
      label: 'Recurring donation status',
      value: donation.statusLabel,
      child: Chip(
        avatar: Icon(
          active ? Icons.check_circle_outline : Icons.schedule_outlined,
          size: 18,
        ),
        label: Text(donation.statusLabel),
        backgroundColor: color,
      ),
    );
  }
}

class _EmptyRecurringState extends StatelessWidget {
  const _EmptyRecurringState();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(30),
        child: Column(
          children: [
            const Icon(Icons.autorenew_outlined, size: 48),
            const SizedBox(height: 12),
            Text(
              'No recurring donations yet',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'Choose the recurring option when donating to a campaign to keep your support going.',
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

class _Banner extends StatelessWidget {
  const _Banner({required this.message, required this.isError});

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isError ? scheme.errorContainer : scheme.secondaryContainer,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        message,
        style: TextStyle(
          color: isError
              ? scheme.onErrorContainer
              : scheme.onSecondaryContainer,
        ),
      ),
    );
  }
}

String _date(DateTime? value) {
  if (value == null) return 'pending';
  final local = value.toLocal();
  return '${local.year}-${local.month.toString().padLeft(2, '0')}-${local.day.toString().padLeft(2, '0')}';
}
