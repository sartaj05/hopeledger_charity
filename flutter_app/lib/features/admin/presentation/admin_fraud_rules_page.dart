import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminFraudRulesPage extends ConsumerStatefulWidget {
  const AdminFraudRulesPage({super.key});

  @override
  ConsumerState<AdminFraudRulesPage> createState() =>
      _AdminFraudRulesPageState();
}

class _AdminFraudRulesPageState extends ConsumerState<AdminFraudRulesPage> {
  List<FraudRuleRecord> _rules = const [];
  bool _loading = true;
  String? _error;
  int? _savingId;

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
      final rules = await ref.read(adminRepositoryProvider).loadFraudRules();
      if (!mounted) return;
      setState(() {
        _rules = rules;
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

  Future<void> _toggle(FraudRuleRecord rule, bool enabled) async {
    await _save(rule, enabled: enabled);
  }

  Future<void> _edit(FraudRuleRecord rule) async {
    final edit = await showDialog<_FraudRuleEdit>(
      context: context,
      builder: (context) => _FraudRuleEditDialog(rule: rule),
    );
    if (edit == null || !mounted) return;
    await _save(
      rule,
      enabled: edit.enabled,
      amountThreshold: edit.amountThreshold,
      countThreshold: edit.countThreshold,
      lookbackHours: edit.lookbackHours,
      lookbackMinutes: edit.lookbackMinutes,
      severity: edit.severity,
      riskScore: edit.riskScore,
    );
  }

  Future<void> _save(
    FraudRuleRecord rule, {
    bool? enabled,
    double? amountThreshold,
    int? countThreshold,
    int? lookbackHours,
    int? lookbackMinutes,
    String? severity,
    int? riskScore,
  }) async {
    setState(() => _savingId = rule.id);
    try {
      final updated = await ref
          .read(adminRepositoryProvider)
          .updateFraudRule(
            rule.id,
            enabled: enabled,
            amountThreshold: amountThreshold,
            countThreshold: countThreshold,
            lookbackHours: lookbackHours,
            lookbackMinutes: lookbackMinutes,
            severity: severity,
            riskScore: riskScore,
          );
      if (!mounted) return;
      setState(() {
        _rules = [
          for (final item in _rules) item.id == updated.id ? updated : item,
        ];
      });
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _savingId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Fraud rule settings'),
        actions: [
          IconButton(
            tooltip: 'Refresh rules',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 960),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Tune automated fraud detection without a redeploy.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Changes are audited and apply to future scans. Keep thresholds conservative and review the case history before disabling a rule.',
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      Text(
                        _error!,
                        style: TextStyle(color: Colors.red.shade700),
                      ),
                    ],
                    const SizedBox(height: 18),
                    if (_loading && _rules.isEmpty)
                      const Center(child: CircularProgressIndicator())
                    else
                      for (final rule in _rules)
                        Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          child: ListTile(
                            leading: Icon(
                              rule.enabled
                                  ? Icons.rule_folder_outlined
                                  : Icons.rule_outlined,
                              color: rule.enabled
                                  ? Theme.of(context).colorScheme.primary
                                  : Colors.grey,
                            ),
                            title: Text(rule.name),
                            subtitle: Text(
                              '${rule.alertType} · ${_thresholdText(rule)} · risk ${rule.riskScore}',
                            ),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                if (_savingId == rule.id)
                                  const SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                else
                                  Switch(
                                    value: rule.enabled,
                                    onChanged: (value) => _toggle(rule, value),
                                  ),
                                IconButton(
                                  tooltip: 'Edit rule',
                                  onPressed: _savingId == rule.id
                                      ? null
                                      : () => _edit(rule),
                                  icon: const Icon(Icons.edit_outlined),
                                ),
                              ],
                            ),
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

String _thresholdText(FraudRuleRecord rule) {
  if (rule.amountThreshold != null) {
    return 'amount ${rule.amountThreshold!.toStringAsFixed(2)}';
  }
  if (rule.countThreshold != null) return 'count ${rule.countThreshold}';
  return 'event based';
}

class _FraudRuleEdit {
  const _FraudRuleEdit({
    required this.enabled,
    required this.amountThreshold,
    required this.countThreshold,
    required this.lookbackHours,
    required this.lookbackMinutes,
    required this.severity,
    required this.riskScore,
  });

  final bool enabled;
  final double? amountThreshold;
  final int? countThreshold;
  final int lookbackHours;
  final int lookbackMinutes;
  final String severity;
  final int riskScore;
}

class _FraudRuleEditDialog extends StatefulWidget {
  const _FraudRuleEditDialog({required this.rule});

  final FraudRuleRecord rule;

  @override
  State<_FraudRuleEditDialog> createState() => _FraudRuleEditDialogState();
}

class _FraudRuleEditDialogState extends State<_FraudRuleEditDialog> {
  late final TextEditingController _amountController;
  late final TextEditingController _countController;
  late final TextEditingController _hoursController;
  late final TextEditingController _minutesController;
  late final TextEditingController _riskController;
  late bool _enabled;
  late String _severity;

  @override
  void initState() {
    super.initState();
    final rule = widget.rule;
    _amountController = TextEditingController(
      text: rule.amountThreshold?.toStringAsFixed(2) ?? '',
    );
    _countController = TextEditingController(
      text: rule.countThreshold?.toString() ?? '',
    );
    _hoursController = TextEditingController(text: '${rule.lookbackHours}');
    _minutesController = TextEditingController(text: '${rule.lookbackMinutes}');
    _riskController = TextEditingController(text: '${rule.riskScore}');
    _enabled = rule.enabled;
    _severity = rule.severity;
  }

  @override
  void dispose() {
    _amountController.dispose();
    _countController.dispose();
    _hoursController.dispose();
    _minutesController.dispose();
    _riskController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text('Edit ${widget.rule.name}'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: _enabled,
              onChanged: (value) => setState(() => _enabled = value),
              title: const Text('Rule enabled'),
            ),
            TextField(
              controller: _amountController,
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              decoration: const InputDecoration(labelText: 'Amount threshold'),
            ),
            TextField(
              controller: _countController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Count threshold'),
            ),
            TextField(
              controller: _hoursController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Lookback hours'),
            ),
            TextField(
              controller: _minutesController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Lookback minutes'),
            ),
            TextField(
              controller: _riskController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(
                labelText: 'Risk score (0-100)',
              ),
            ),
            DropdownButtonFormField<String>(
              initialValue: _severity,
              decoration: const InputDecoration(labelText: 'Severity'),
              items: const [
                DropdownMenuItem(value: 'LOW', child: Text('Low')),
                DropdownMenuItem(value: 'MEDIUM', child: Text('Medium')),
                DropdownMenuItem(value: 'HIGH', child: Text('High')),
                DropdownMenuItem(value: 'CRITICAL', child: Text('Critical')),
              ],
              onChanged: (value) {
                if (value != null) setState(() => _severity = value);
              },
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(
            context,
            _FraudRuleEdit(
              enabled: _enabled,
              amountThreshold: double.tryParse(_amountController.text.trim()),
              countThreshold: int.tryParse(_countController.text.trim()),
              lookbackHours: int.tryParse(_hoursController.text.trim()) ?? 24,
              lookbackMinutes:
                  int.tryParse(_minutesController.text.trim()) ?? 10,
              severity: _severity,
              riskScore: int.tryParse(_riskController.text.trim()) ?? 50,
            ),
          ),
          child: const Text('Save rule'),
        ),
      ],
    );
  }
}
