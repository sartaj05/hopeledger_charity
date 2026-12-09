import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminAuditPage extends ConsumerStatefulWidget {
  const AdminAuditPage({super.key});

  @override
  ConsumerState<AdminAuditPage> createState() => _AdminAuditPageState();
}

class _AdminAuditPageState extends ConsumerState<AdminAuditPage> {
  final _searchController = TextEditingController();
  AuditLogPage? _pageData;
  String _severity = '';
  String _actionType = '';
  int _page = 1;
  String? _error;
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

  Future<void> _load({int? page}) async {
    final nextPage = page ?? _page;
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final result = await ref
          .read(adminRepositoryProvider)
          .loadAuditLogs(
            page: nextPage,
            search: _searchController.text,
            severity: _severity,
            actionType: _actionType,
          );
      if (!mounted) return;
      setState(() {
        _page = nextPage;
        _pageData = result;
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

  Future<void> _openDetail(AuditLogRecord log) async {
    try {
      final detail = await ref
          .read(adminRepositoryProvider)
          .loadAuditLog(log.id);
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (context) => _AuditDetailDialog(log: detail),
      );
    } on AdminFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = _pageData;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Audit logs'),
        actions: [
          IconButton(
            tooltip: 'Refresh logs',
            onPressed: _loading ? null : () => _load(page: _page),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _load(page: _page),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1180),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Track privileged platform actions.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Search the server-side audit history to identify who performed an action and which record it affected.',
                      style: TextStyle(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      _ErrorBanner(
                        message: _error!,
                        onRetry: () => _load(page: _page),
                      ),
                    ],
                    if (data != null) ...[
                      const SizedBox(height: 18),
                      _SummaryRow(summary: data.summary),
                    ],
                    const SizedBox(height: 18),
                    _FilterPanel(
                      searchController: _searchController,
                      severity: _severity,
                      actionType: _actionType,
                      onSeverityChanged: (value) {
                        setState(() => _severity = value ?? '');
                        _load(page: 1);
                      },
                      onActionChanged: (value) {
                        setState(() => _actionType = value ?? '');
                        _load(page: 1);
                      },
                      onSearch: () => _load(page: 1),
                    ),
                    const SizedBox(height: 18),
                    if (_loading && data == null)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 72),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (data == null || data.results.isEmpty)
                      const Card(
                        child: Padding(
                          padding: EdgeInsets.all(32),
                          child: Center(
                            child: Text('No audit logs match these filters.'),
                          ),
                        ),
                      )
                    else
                      _AuditList(data: data, onTap: _openDetail),
                    if (data != null) ...[
                      const SizedBox(height: 14),
                      _Pagination(
                        page: _page,
                        count: data.count,
                        hasPrevious: data.hasPrevious,
                        hasNext: data.hasNext,
                        loading: _loading,
                        onPrevious: () => _load(page: _page - 1),
                        onNext: () => _load(page: _page + 1),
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

class _SummaryRow extends StatelessWidget {
  const _SummaryRow({required this.summary});

  final AuditLogSummary summary;

  @override
  Widget build(BuildContext context) {
    final items = [
      ('Total logs', summary.totalLogs, Icons.receipt_long_outlined),
      ('High severity', summary.highLogs, Icons.warning_amber_outlined),
      ('Critical', summary.criticalLogs, Icons.error_outline),
      ('Fraud actions', summary.fraudActions, Icons.shield_outlined),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 760 ? 4 : 2;
        final width = (constraints.maxWidth - ((columns - 1) * 10)) / columns;
        return Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            for (final item in items)
              SizedBox(
                width: width,
                child: Card(
                  margin: EdgeInsets.zero,
                  child: ListTile(
                    leading: Icon(
                      item.$3,
                      color: Theme.of(context).colorScheme.primary,
                    ),
                    title: Text(item.$1),
                    subtitle: Text('${item.$2}'),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _FilterPanel extends StatelessWidget {
  const _FilterPanel({
    required this.searchController,
    required this.severity,
    required this.actionType,
    required this.onSeverityChanged,
    required this.onActionChanged,
    required this.onSearch,
  });

  final TextEditingController searchController;
  final String severity;
  final String actionType;
  final ValueChanged<String?> onSeverityChanged;
  final ValueChanged<String?> onActionChanged;
  final VoidCallback onSearch;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Wrap(
          spacing: 10,
          runSpacing: 10,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            SizedBox(
              width: 310,
              child: TextField(
                controller: searchController,
                onSubmitted: (_) => onSearch(),
                decoration: const InputDecoration(
                  labelText: 'Search logs',
                  hintText: 'Actor, action, target, IP, message',
                  prefixIcon: Icon(Icons.search),
                ),
              ),
            ),
            _Select(
              value: severity,
              label: 'Severity',
              items: const {
                '': 'All severity',
                'LOW': 'Low',
                'MEDIUM': 'Medium',
                'HIGH': 'High',
                'CRITICAL': 'Critical',
              },
              onChanged: onSeverityChanged,
            ),
            _Select(
              value: actionType,
              label: 'Action',
              items: const {
                '': 'All actions',
                'CHARITY_PROFILE_APPROVED': 'Charity approved',
                'CHARITY_PROFILE_REJECTED': 'Charity rejected',
                'CAMPAIGN_APPROVED': 'Campaign approved',
                'CAMPAIGN_REJECTED': 'Campaign rejected',
                'HELP_REQUEST_APPROVED': 'Help approved',
                'HELP_REQUEST_REJECTED': 'Help rejected',
                'FRAUD_ALERT_REVIEWED': 'Fraud reviewed',
                'FRAUD_ALERT_RESOLVED': 'Fraud resolved',
                'USER_BLOCKED': 'User blocked',
              },
              onChanged: onActionChanged,
            ),
            FilledButton.icon(
              onPressed: onSearch,
              icon: const Icon(Icons.search),
              label: const Text('Search'),
            ),
          ],
        ),
      ),
    );
  }
}

class _Select extends StatelessWidget {
  const _Select({
    required this.value,
    required this.label,
    required this.items,
    required this.onChanged,
  });

  final String value;
  final String label;
  final Map<String, String> items;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 195,
      child: DropdownButtonFormField<String>(
        initialValue: value,
        decoration: InputDecoration(labelText: label),
        items: [
          for (final item in items.entries)
            DropdownMenuItem(
              value: item.key,
              child: Text(item.value, overflow: TextOverflow.ellipsis),
            ),
        ],
        onChanged: onChanged,
      ),
    );
  }
}

class _AuditList extends StatelessWidget {
  const _AuditList({required this.data, required this.onTap});

  final AuditLogPage data;
  final ValueChanged<AuditLogRecord> onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(
          children: [
            for (final log in data.results)
              ListTile(
                onTap: () => onTap(log),
                leading: CircleAvatar(
                  backgroundColor: _severityColor(
                    log.severity,
                  ).withValues(alpha: .12),
                  child: Icon(
                    Icons.receipt_long_outlined,
                    color: _severityColor(log.severity),
                  ),
                ),
                title: Text(
                  log.actionLabel,
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                subtitle: Text(
                  '${log.actorEmail} · ${log.targetDisplay ?? log.targetModel ?? 'No target'}\n${log.message}',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
                isThreeLine: true,
                trailing: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      log.severityLabel,
                      style: TextStyle(
                        color: _severityColor(log.severity),
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      _formatDate(log.createdAt),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _Pagination extends StatelessWidget {
  const _Pagination({
    required this.page,
    required this.count,
    required this.hasPrevious,
    required this.hasNext,
    required this.loading,
    required this.onPrevious,
    required this.onNext,
  });

  final int page;
  final int count;
  final bool hasPrevious;
  final bool hasNext;
  final bool loading;
  final VoidCallback onPrevious;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        OutlinedButton.icon(
          onPressed: !loading && hasPrevious ? onPrevious : null,
          icon: const Icon(Icons.chevron_left),
          label: const Text('Previous'),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14),
          child: Text('Page $page · $count total'),
        ),
        OutlinedButton.icon(
          onPressed: !loading && hasNext ? onNext : null,
          icon: const Icon(Icons.chevron_right),
          label: const Text('Next'),
        ),
      ],
    );
  }
}

class _AuditDetailDialog extends StatelessWidget {
  const _AuditDetailDialog({required this.log});

  final AuditLogRecord log;

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(log.actionLabel),
      content: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            _Line(label: 'Actor', value: log.actorEmail),
            _Line(label: 'Severity', value: log.severityLabel),
            _Line(
              label: 'Target',
              value: log.targetDisplay ?? log.targetModel ?? 'No target',
            ),
            _Line(label: 'Target ID', value: log.targetId ?? 'N/A'),
            _Line(label: 'IP address', value: log.ipAddress ?? 'Not recorded'),
            const SizedBox(height: 10),
            Text(log.message),
            if (log.metadata.isNotEmpty) ...[
              const SizedBox(height: 12),
              Text('Metadata', style: Theme.of(context).textTheme.labelLarge),
              const SizedBox(height: 4),
              SelectableText(log.metadata.toString()),
            ],
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close'),
        ),
      ],
    );
  }
}

class _Line extends StatelessWidget {
  const _Line({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: '$label: ',
              style: const TextStyle(fontWeight: FontWeight.w800),
            ),
            TextSpan(text: value),
          ],
        ),
      ),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Theme.of(context).colorScheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Icon(
              Icons.error_outline,
              color: Theme.of(context).colorScheme.error,
            ),
            const SizedBox(width: 10),
            Expanded(child: Text(message)),
            TextButton(onPressed: onRetry, child: const Text('Retry')),
          ],
        ),
      ),
    );
  }
}

Color _severityColor(String value) {
  switch (value) {
    case 'CRITICAL':
      return Colors.red.shade900;
    case 'HIGH':
      return Colors.red.shade700;
    case 'MEDIUM':
      return Colors.orange.shade800;
    default:
      return Colors.blue.shade700;
  }
}

String _formatDate(DateTime? value) {
  if (value == null) return '—';
  return '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
}
