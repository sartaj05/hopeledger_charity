import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminNotificationOpsPage extends ConsumerStatefulWidget {
  const AdminNotificationOpsPage({super.key});

  @override
  ConsumerState<AdminNotificationOpsPage> createState() =>
      _AdminNotificationOpsPageState();
}

class _AdminNotificationOpsPageState
    extends ConsumerState<AdminNotificationOpsPage> {
  NotificationTemplateListData? _templates;
  NotificationDeliveryAnalytics? _analytics;
  String? _error;
  String? _success;
  bool _loading = true;
  bool _saving = false;
  int _days = 30;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  Future<void> _load() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final repository = ref.read(adminRepositoryProvider);
      final values = await Future.wait<Object>([
        repository.loadNotificationTemplates(),
        repository.loadNotificationDeliveryAnalytics(days: _days),
      ]);
      if (!mounted) return;
      setState(() {
        _templates = values[0] as NotificationTemplateListData;
        _analytics = values[1] as NotificationDeliveryAnalytics;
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

  Future<void> _editTemplate(NotificationTemplate? template) async {
    final data = _templates;
    if (data == null) return;
    final existingTypes = data.templates.map((item) => item.notificationType);
    final available = data.availableTypes
        .where(
          (item) => template != null || !existingTypes.contains(item.value),
        )
        .toList();
    if (template == null && available.isEmpty) {
      setState(() => _error = 'All notification types already have templates.');
      return;
    }

    var notificationType = template?.notificationType ?? available.first.value;
    var isActive = template?.isActive ?? true;
    final titleController = TextEditingController(
      text: template?.titleTemplate ?? '',
    );
    final messageController = TextEditingController(
      text: template?.messageTemplate ?? '',
    );
    final result = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text(
            template == null ? 'Create notification template' : 'Edit template',
          ),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (template == null)
                  DropdownButtonFormField<String>(
                    initialValue: notificationType,
                    decoration: const InputDecoration(
                      labelText: 'Notification type',
                    ),
                    items: available
                        .map(
                          (item) => DropdownMenuItem(
                            value: item.value,
                            child: Text(item.label),
                          ),
                        )
                        .toList(),
                    onChanged: (value) {
                      if (value != null) {
                        setDialogState(() => notificationType = value);
                      }
                    },
                  ),
                const SizedBox(height: 12),
                TextField(
                  controller: titleController,
                  maxLength: 255,
                  decoration: const InputDecoration(
                    labelText: 'Title template',
                    hintText: 'Donation received for {recipient_email}',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: messageController,
                  minLines: 4,
                  maxLines: 8,
                  maxLength: 2000,
                  decoration: const InputDecoration(
                    labelText: 'Message template',
                    hintText:
                        'Use metadata placeholders such as {campaign_id}.',
                  ),
                ),
                SwitchListTile.adaptive(
                  contentPadding: EdgeInsets.zero,
                  value: isActive,
                  onChanged: (value) => setDialogState(() => isActive = value),
                  title: const Text('Use this template for new notifications'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                if (titleController.text.trim().isEmpty ||
                    messageController.text.trim().isEmpty) {
                  return;
                }
                Navigator.pop(dialogContext, true);
              },
              child: const Text('Save template'),
            ),
          ],
        ),
      ),
    );
    final titleTemplate = titleController.text.trim();
    final messageTemplate = messageController.text.trim();
    titleController.dispose();
    messageController.dispose();
    if (result != true || !mounted) return;

    setState(() {
      _saving = true;
      _error = null;
      _success = null;
    });
    try {
      final repository = ref.read(adminRepositoryProvider);
      if (template == null) {
        await repository.createNotificationTemplate(
          notificationType: notificationType,
          titleTemplate: titleTemplate,
          messageTemplate: messageTemplate,
          isActive: isActive,
        );
      } else {
        await repository.updateNotificationTemplate(
          template.id,
          titleTemplate: titleTemplate,
          messageTemplate: messageTemplate,
          isActive: isActive,
        );
      }
      if (!mounted) return;
      setState(() => _success = 'Notification template saved.');
      await _load();
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final analytics = _analytics;
    final templates = _templates;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Notification operations'),
        actions: [
          IconButton(
            tooltip: 'Refresh notification operations',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Templates and delivery health',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Template changes affect future notifications only. Delivery analytics are read-only operational evidence.',
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      _MessageCard(text: _error!, error: true),
                    ],
                    if (_success != null) ...[
                      const SizedBox(height: 16),
                      _MessageCard(text: _success!, error: false),
                    ],
                    const SizedBox(height: 20),
                    if (_loading && analytics == null)
                      const Center(child: CircularProgressIndicator())
                    else ...[
                      _AnalyticsSection(
                        analytics: analytics,
                        days: _days,
                        onDaysChanged: (value) {
                          setState(() => _days = value);
                          _load();
                        },
                      ),
                      const SizedBox(height: 20),
                      _TemplateSection(
                        templates: templates?.templates ?? const [],
                        saving: _saving,
                        onCreate: () => _editTemplate(null),
                        onEdit: _editTemplate,
                      ),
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

class _AnalyticsSection extends StatelessWidget {
  const _AnalyticsSection({
    required this.analytics,
    required this.days,
    required this.onDaysChanged,
  });

  final NotificationDeliveryAnalytics? analytics;
  final int days;
  final ValueChanged<int> onDaysChanged;

  @override
  Widget build(BuildContext context) {
    final data = analytics;
    if (data == null) {
      return const _MessageCard(
        text: 'No notification delivery analytics are available yet.',
        error: false,
      );
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Push delivery analytics',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                SizedBox(
                  width: 150,
                  child: DropdownButtonFormField<int>(
                    initialValue: days,
                    decoration: const InputDecoration(labelText: 'Window'),
                    items: const [
                      DropdownMenuItem(value: 7, child: Text('7 days')),
                      DropdownMenuItem(value: 30, child: Text('30 days')),
                      DropdownMenuItem(value: 90, child: Text('90 days')),
                    ],
                    onChanged: (value) {
                      if (value != null) onDaysChanged(value);
                    },
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _Metric(label: 'Deliveries', value: '${data.totalDeliveries}'),
                _Metric(label: 'Sent', value: '${data.sentCount}'),
                _Metric(
                  label: 'Sent rate',
                  value: '${data.sentRatePercent.toStringAsFixed(1)}%',
                ),
                _Metric(
                  label: 'Failed',
                  value: '${data.statusCounts['FAILED'] ?? 0}',
                ),
              ],
            ),
            if (data.byType.isNotEmpty) ...[
              const SizedBox(height: 16),
              for (final item in data.byType)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                  title: Text(item.notificationType),
                  subtitle: Text('${item.sent} sent · ${item.failed} failed'),
                  trailing: Text('${item.count} total'),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

class _TemplateSection extends StatelessWidget {
  const _TemplateSection({
    required this.templates,
    required this.saving,
    required this.onCreate,
    required this.onEdit,
  });

  final List<NotificationTemplate> templates;
  final bool saving;
  final VoidCallback onCreate;
  final ValueChanged<NotificationTemplate> onEdit;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Notification templates',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                FilledButton.icon(
                  onPressed: saving ? null : onCreate,
                  icon: const Icon(Icons.add),
                  label: const Text('New template'),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Supported placeholders include {recipient_email}, {target_url}, and keys supplied in notification metadata.',
              style: TextStyle(color: Colors.blueGrey.shade700),
            ),
            const SizedBox(height: 16),
            if (templates.isEmpty)
              const Text(
                'No custom templates are active. Built-in messages remain in use.',
              )
            else
              for (final template in templates)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(
                    template.isActive
                        ? Icons.notifications_active_outlined
                        : Icons.notifications_off_outlined,
                  ),
                  title: Text(template.notificationTypeLabel),
                  subtitle: Text(
                    '${template.titleTemplate}\n${template.messageTemplate}',
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                  ),
                  isThreeLine: true,
                  trailing: OutlinedButton(
                    onPressed: saving ? null : () => onEdit(template),
                    child: const Text('Edit'),
                  ),
                ),
          ],
        ),
      ),
    );
  }
}

class _Metric extends StatelessWidget {
  const _Metric({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 150,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.blueGrey.shade50,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 4),
          Text(
            value,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
          ),
        ],
      ),
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard({required this.text, required this.error});

  final String text;
  final bool error;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: error
          ? Theme.of(context).colorScheme.errorContainer
          : Colors.blueGrey.shade50,
      child: Padding(padding: const EdgeInsets.all(16), child: Text(text)),
    );
  }
}
