import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminReportsPage extends ConsumerStatefulWidget {
  const AdminReportsPage({super.key});

  @override
  ConsumerState<AdminReportsPage> createState() => _AdminReportsPageState();
}

class _AdminReportsPageState extends ConsumerState<AdminReportsPage> {
  static const reportOptions = <String, String>{
    'SUMMARY': 'Executive summary',
    'DONATIONS': 'Donations',
    'REFUNDS': 'Refunds',
    'TAX': '80G / Form 10BD-10BE',
    'FCRA': 'FCRA',
    'SETTLEMENTS': 'Settlements',
  };

  AdvancedReportData? _data;
  String _reportType = 'SUMMARY';
  final _fromController = TextEditingController();
  final _toController = TextEditingController();
  String? _error;
  String? _saving;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_load);
  }

  @override
  void dispose() {
    _fromController.dispose();
    _toController.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await ref.read(adminRepositoryProvider).loadAdvancedReport(
            report: _reportType,
            dateFrom: _fromController.text,
            dateTo: _toController.text,
          );
      if (!mounted) return;
      setState(() {
        _data = data;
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

  Future<void> _download(String format) async {
    setState(() => _saving = format);
    try {
      await ref.read(adminRepositoryProvider).downloadAdvancedReport(
            report: _reportType,
            format: format,
            dateFrom: _fromController.text,
            dateTo: _toController.text,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('${format.toUpperCase()} report saved.')),
      );
    } on AdminFailure catch (error) {
      if (!mounted) return;
      setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _saving = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = _data;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Advanced reports'),
        actions: [
          IconButton(
            tooltip: 'Refresh report',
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
                constraints: const BoxConstraints(maxWidth: 1180),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Export donations, refunds, tax, FCRA, and settlement evidence.',
                      style: Theme.of(context)
                          .textTheme
                          .headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 16),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Wrap(
                          spacing: 12,
                          runSpacing: 12,
                          crossAxisAlignment: WrapCrossAlignment.end,
                          children: [
                            SizedBox(
                              width: 230,
                              child: DropdownButtonFormField<String>(
                                initialValue: _reportType,
                                decoration: const InputDecoration(
                                  labelText: 'Report',
                                ),
                                items: reportOptions.entries
                                    .map(
                                      (entry) => DropdownMenuItem(
                                        value: entry.key,
                                        child: Text(entry.value),
                                      ),
                                    )
                                    .toList(),
                                onChanged: (value) {
                                  if (value == null) return;
                                  setState(() => _reportType = value);
                                  _load();
                                },
                              ),
                            ),
                            _dateField(_fromController, 'From (YYYY-MM-DD)'),
                            _dateField(_toController, 'To (YYYY-MM-DD)'),
                            FilledButton(
                              onPressed: _loading ? null : _load,
                              child: const Text('Apply range'),
                            ),
                            OutlinedButton.icon(
                              onPressed: _saving == null
                                  ? () => _download('csv')
                                  : null,
                              icon: const Icon(Icons.download_outlined),
                              label: Text(_saving == 'csv' ? 'Saving…' : 'CSV'),
                            ),
                            OutlinedButton.icon(
                              onPressed: _saving == null
                                  ? () => _download('pdf')
                                  : null,
                              icon: const Icon(Icons.picture_as_pdf_outlined),
                              label: Text(_saving == 'pdf' ? 'Saving…' : 'PDF'),
                            ),
                          ],
                        ),
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 16),
                      _ErrorBanner(message: _error!, onRetry: _load),
                    ],
                    if (_loading && data == null)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 80),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (data != null) ...[
                      const SizedBox(height: 20),
                      _SummaryGrid(summary: data.summary),
                      if (_reportType != 'SUMMARY') ...[
                        const SizedBox(height: 20),
                        _ResultsTable(rows: data.results),
                      ],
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

  Widget _dateField(TextEditingController controller, String label) {
    return SizedBox(
      width: 165,
      child: TextField(
        controller: controller,
        decoration: InputDecoration(labelText: label),
        keyboardType: TextInputType.datetime,
      ),
    );
  }
}

class _SummaryGrid extends StatelessWidget {
  const _SummaryGrid({required this.summary});

  final Map<String, dynamic> summary;

  @override
  Widget build(BuildContext context) {
    final cards = <Widget>[];
    for (final section in summary.entries) {
      if (section.value is! Map) continue;
      final values = (section.value as Map).map(
        (key, value) => MapEntry('$key', value),
      );
      cards.add(
        SizedBox(
          width: 250,
          child: Card(
            margin: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    section.key.toUpperCase(),
                    style: Theme.of(context).textTheme.labelLarge?.copyWith(
                          color: Theme.of(context).colorScheme.primary,
                          fontWeight: FontWeight.w800,
                        ),
                  ),
                  const SizedBox(height: 10),
                  for (final value in values.entries.take(4))
                    Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Flexible(child: Text(value.key.replaceAll('_', ' '))),
                          const SizedBox(width: 8),
                          Flexible(
                            child: Text(
                              '${value.value ?? '—'}',
                              textAlign: TextAlign.end,
                              style: const TextStyle(fontWeight: FontWeight.w800),
                            ),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      );
    }
    return Wrap(spacing: 12, runSpacing: 12, children: cards);
  }
}

class _ResultsTable extends StatelessWidget {
  const _ResultsTable({required this.rows});

  final List<Map<String, dynamic>> rows;

  @override
  Widget build(BuildContext context) {
    final columns = rows.isEmpty ? <String>[] : rows.first.keys.take(6).toList();
    if (rows.isEmpty) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(28),
          child: Center(child: Text('No records match this report range.')),
        ),
      );
    }
    return Card(
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: DataTable(
          columns: [
            for (final column in columns)
              DataColumn(label: Text(column.replaceAll('_', ' '))),
          ],
          rows: [
            for (final row in rows)
              DataRow(
                cells: [
                  for (final column in columns)
                    DataCell(
                      ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 220),
                        child: Text(
                          '${row[column] ?? '—'}',
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ),
                ],
              ),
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
      child: ListTile(
        leading: const Icon(Icons.error_outline),
        title: Text(message),
        trailing: TextButton(onPressed: onRetry, child: const Text('Retry')),
      ),
    );
  }
}
