import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminFraudRiskProfilesPage extends ConsumerStatefulWidget {
  const AdminFraudRiskProfilesPage({super.key});

  @override
  ConsumerState<AdminFraudRiskProfilesPage> createState() =>
      _AdminFraudRiskProfilesPageState();
}

class _AdminFraudRiskProfilesPageState
    extends ConsumerState<AdminFraudRiskProfilesPage> {
  final _searchController = TextEditingController();
  List<FraudRiskProfileRecord> _profiles = const [];
  String _status = '';
  String? _error;
  String? _success;
  String? _actionKey;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final data = await ref
          .read(adminRepositoryProvider)
          .loadFraudRiskProfiles(
            search: _searchController.text,
            status: _status,
          );
      if (!mounted) return;
      setState(() {
        _profiles = data.profiles;
        _loading = false;
      });
    } on AdminFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _reviewHold(
    SettlementHoldRecord hold,
    String action,
  ) async {
    final note = await _askReviewNote(action);
    if (note == null || !mounted) return;
    setState(() {
      _actionKey = '${action.toLowerCase()}-${hold.id}';
      _error = null;
      _success = null;
    });
    try {
      await ref.read(adminRepositoryProvider).reviewSettlementHold(
            hold.id,
            action: action,
            reviewNote: note,
          );
      if (!mounted) return;
      setState(
        () => _success = action == 'RELEASE'
            ? 'Settlement hold released.'
            : 'Settlement hold confirmed and remains blocked.',
      );
      await _load();
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _actionKey = null);
    }
  }

  Future<String?> _askReviewNote(String action) async {
    final controller = TextEditingController();
    final result = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(
          action == 'RELEASE'
              ? 'Release settlement hold'
              : 'Confirm settlement hold',
        ),
        content: TextField(
          controller: controller,
          autofocus: true,
          minLines: 3,
          maxLines: 6,
          decoration: const InputDecoration(
            labelText: 'Reviewer note',
            hintText: 'Record the evidence and decision reason.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text.trim()),
            child: Text(action == 'RELEASE' ? 'Release' : 'Confirm'),
          ),
        ],
      ),
    );
    controller.dispose();
    return result;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Donor risk profiles'),
        actions: [
          IconButton(
            tooltip: 'Refresh risk profiles',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Composite donor and payment risk',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'High-risk profiles pause charity settlement until a reviewer releases or confirms the hold.',
                      style: TextStyle(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      _RiskMessage(message: _error!, isError: true),
                    ],
                    if (_success != null) ...[
                      const SizedBox(height: 16),
                      _RiskMessage(message: _success!, isError: false),
                    ],
                    const SizedBox(height: 18),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Wrap(
                          spacing: 10,
                          runSpacing: 10,
                          crossAxisAlignment: WrapCrossAlignment.center,
                          children: [
                            SizedBox(
                              width: 280,
                              child: TextField(
                                controller: _searchController,
                                onSubmitted: (_) => _load(),
                                decoration: const InputDecoration(
                                  labelText: 'Search donor',
                                  prefixIcon: Icon(Icons.search),
                                ),
                              ),
                            ),
                            SizedBox(
                              width: 180,
                              child: DropdownButtonFormField<String>(
                                initialValue: _status,
                                decoration: const InputDecoration(
                                  labelText: 'Profile status',
                                ),
                                items: const [
                                  DropdownMenuItem(
                                    value: '',
                                    child: Text('All profiles'),
                                  ),
                                  DropdownMenuItem(
                                    value: 'HOLD',
                                    child: Text('Settlement hold'),
                                  ),
                                  DropdownMenuItem(
                                    value: 'REVIEW',
                                    child: Text('Review required'),
                                  ),
                                  DropdownMenuItem(
                                    value: 'MONITOR',
                                    child: Text('Monitor'),
                                  ),
                                  DropdownMenuItem(
                                    value: 'CLEAR',
                                    child: Text('Clear'),
                                  ),
                                ],
                                onChanged: (value) {
                                  setState(() => _status = value ?? '');
                                  _load();
                                },
                              ),
                            ),
                            FilledButton.icon(
                              onPressed: _load,
                              icon: const Icon(Icons.search),
                              label: const Text('Search'),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 18),
                    if (_loading && _profiles.isEmpty)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 72),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (_profiles.isEmpty)
                      const Card(
                        child: Padding(
                          padding: EdgeInsets.all(32),
                          child: Center(
                            child: Text('No donor risk profiles found.'),
                          ),
                        ),
                      )
                    else
                      for (final profile in _profiles)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: _RiskProfileCard(
                            profile: profile,
                            actionKey: _actionKey,
                            onReviewHold: _reviewHold,
                          ),
                        ),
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

class _RiskProfileCard extends StatelessWidget {
  const _RiskProfileCard({
    required this.profile,
    required this.actionKey,
    required this.onReviewHold,
  });

  final FraudRiskProfileRecord profile;
  final String? actionKey;
  final Future<void> Function(SettlementHoldRecord hold, String action)
      onReviewHold;

  @override
  Widget build(BuildContext context) {
    final color = _riskColor(profile.riskBand);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.shield_outlined, color: color, size: 30),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        profile.donorEmail ?? profile.username ?? 'Donor',
                        style: Theme.of(context)
                            .textTheme
                            .titleMedium
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${profile.status} · ${profile.activeSignalCount} active signal(s)',
                        style: TextStyle(color: Colors.blueGrey.shade700),
                      ),
                    ],
                  ),
                ),
                _RiskPill(
                  text: '${profile.riskScore}/100 · ${profile.riskBand}',
                  color: color,
                ),
              ],
            ),
            if (profile.lastScannedAt != null) ...[
              const SizedBox(height: 10),
              Text(
                'Last scanned ${profile.lastScannedAt!.toLocal()}',
                style: TextStyle(color: Colors.blueGrey.shade700),
              ),
            ],
            if (profile.activeHolds.isNotEmpty) ...[
              const SizedBox(height: 14),
              for (final hold in profile.activeHolds)
                _HoldRow(
                  hold: hold,
                  actionKey: actionKey,
                  onReview: onReviewHold,
                ),
            ],
          ],
        ),
      ),
    );
  }
}

class _HoldRow extends StatelessWidget {
  const _HoldRow({
    required this.hold,
    required this.actionKey,
    required this.onReview,
  });

  final SettlementHoldRecord hold;
  final String? actionKey;
  final Future<void> Function(SettlementHoldRecord hold, String action)
      onReview;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.orange.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.orange.withValues(alpha: 0.35)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Settlement hold #${hold.id} · ${hold.status}',
            style: const TextStyle(fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 6),
          Text(hold.reason),
          if (hold.transactionId != null) ...[
            const SizedBox(height: 4),
            Text('Transaction ${hold.transactionId}'),
          ],
          const SizedBox(height: 10),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: 8,
            children: [
              OutlinedButton(
                onPressed: actionKey == 'release-${hold.id}'
                    ? null
                    : () => onReview(hold, 'RELEASE'),
                child: const Text('Release settlement'),
              ),
              FilledButton(
                onPressed: actionKey == 'confirm-${hold.id}'
                    ? null
                    : () => onReview(hold, 'CONFIRM'),
                child: const Text('Confirm hold'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _RiskMessage extends StatelessWidget {
  const _RiskMessage({required this.message, required this.isError});

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final color = isError ? Colors.red : Colors.green;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Icon(isError ? Icons.error_outline : Icons.check_circle_outline,
              color: color),
          const SizedBox(width: 10),
          Expanded(child: Text(message)),
        ],
      ),
    );
  }
}

class _RiskPill extends StatelessWidget {
  const _RiskPill({required this.text, required this.color});

  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        text,
        style: TextStyle(color: color, fontWeight: FontWeight.w800),
      ),
    );
  }
}

Color _riskColor(String band) {
  switch (band) {
    case 'CRITICAL':
      return Colors.red.shade700;
    case 'HIGH':
      return Colors.deepOrange.shade700;
    case 'MEDIUM':
      return Colors.orange.shade800;
    default:
      return Colors.green.shade700;
  }
}
