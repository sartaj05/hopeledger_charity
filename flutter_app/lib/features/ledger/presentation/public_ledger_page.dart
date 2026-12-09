import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../data/ledger_models.dart';
import '../data/ledger_repository.dart';

class PublicLedgerPage extends ConsumerStatefulWidget {
  const PublicLedgerPage({super.key});

  @override
  ConsumerState<PublicLedgerPage> createState() => _PublicLedgerPageState();
}

class _PublicLedgerPageState extends ConsumerState<PublicLedgerPage> {
  final _searchController = TextEditingController();
  List<PublicLedgerEntry> _entries = const [];
  String _donationType = 'ALL';
  DateTime? _dateFrom;
  DateTime? _dateTo;
  String? _error;
  int _page = 1;
  int _totalCount = 0;
  bool _hasNext = false;
  bool _hasPrevious = false;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadPage);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadPage({int page = 1, bool showLoading = true}) async {
    if (showLoading && mounted) setState(() => _loading = true);

    try {
      final data = await ref
          .read(ledgerRepositoryProvider)
          .loadPage(
            page: page,
            search: _searchController.text,
            donationType: _donationType,
            dateFrom: _dateFrom,
            dateTo: _dateTo,
          );
      if (!mounted) return;
      setState(() {
        _entries = data.entries;
        _page = page;
        _totalCount = data.totalCount;
        _hasNext = data.hasNext;
        _hasPrevious = data.hasPrevious;
        _error = null;
        _loading = false;
      });
    } on LedgerFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _pickDate({required bool from}) async {
    final current = from ? _dateFrom : _dateTo;
    final selected = await showDatePicker(
      context: context,
      initialDate: current ?? DateTime.now(),
      firstDate: DateTime(2020),
      lastDate: DateTime.now(),
      helpText: from ? 'Select start date' : 'Select end date',
    );
    if (selected == null || !mounted) return;
    setState(() {
      if (from) {
        _dateFrom = selected;
      } else {
        _dateTo = selected;
      }
    });
    await _loadPage();
  }

  Future<void> _clearDates() async {
    setState(() {
      _dateFrom = null;
      _dateTo = null;
    });
    await _loadPage();
  }

  @override
  Widget build(BuildContext context) {
    final pageStart = _totalCount == 0 ? 0 : ((_page - 1) * 10) + 1;
    final pageEnd = pageStart == 0 ? 0 : pageStart + _entries.length - 1;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Public donation ledger'),
        actions: [
          IconButton(
            tooltip: 'Refresh ledger',
            onPressed: _loading ? null : () => _loadPage(showLoading: false),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _loadPage(showLoading: false),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 960),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _LedgerIntro(totalCount: _totalCount),
                    const SizedBox(height: 18),
                    _LedgerFilters(
                      searchController: _searchController,
                      donationType: _donationType,
                      dateFrom: _dateFrom,
                      dateTo: _dateTo,
                      loading: _loading,
                      onSearch: () => _loadPage(),
                      onTypeChanged: (value) {
                        setState(() => _donationType = value ?? 'ALL');
                        _loadPage();
                      },
                      onPickFrom: () => _pickDate(from: true),
                      onPickTo: () => _pickDate(from: false),
                      onClearDates: _dateFrom == null && _dateTo == null
                          ? null
                          : _clearDates,
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 14),
                      _MessageBanner(message: _error!, isError: true),
                    ],
                    const SizedBox(height: 18),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text(
                                  'Public records',
                                  style: Theme.of(context).textTheme.titleLarge
                                      ?.copyWith(fontWeight: FontWeight.w800),
                                ),
                                Text(
                                  '$pageStart-$pageEnd of $_totalCount',
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ],
                            ),
                            const SizedBox(height: 14),
                            if (_loading && _entries.isEmpty)
                              const Padding(
                                padding: EdgeInsets.all(28),
                                child: Center(
                                  child: CircularProgressIndicator(),
                                ),
                              )
                            else if (!_loading && _entries.isEmpty)
                              const _EmptyLedger()
                            else
                              for (final entry in _entries)
                                _LedgerEntryTile(
                                  entry: entry,
                                  onTap: () => context.push(
                                    '/ledger/${Uri.encodeComponent(entry.transactionId)}',
                                    extra: entry,
                                  ),
                                ),
                            if (_entries.isNotEmpty) ...[
                              const SizedBox(height: 12),
                              _PaginationControls(
                                page: _page,
                                hasNext: _hasNext,
                                hasPrevious: _hasPrevious,
                                loading: _loading,
                                onPrevious: () => _loadPage(page: _page - 1),
                                onNext: () => _loadPage(page: _page + 1),
                              ),
                            ],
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

class _LedgerIntro extends StatelessWidget {
  const _LedgerIntro({required this.totalCount});

  final int totalCount;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Theme.of(context).colorScheme.primaryContainer,
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.shield_outlined,
              size: 34,
              color: Theme.of(context).colorScheme.primary,
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Read-only public transparency trail',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Successful public donations appear here without exposing private donor details. ${totalCount == 0 ? '' : '$totalCount ledger records are available.'}',
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.onPrimaryContainer,
                      height: 1.45,
                    ),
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

class _LedgerFilters extends StatelessWidget {
  const _LedgerFilters({
    required this.searchController,
    required this.donationType,
    required this.dateFrom,
    required this.dateTo,
    required this.loading,
    required this.onSearch,
    required this.onTypeChanged,
    required this.onPickFrom,
    required this.onPickTo,
    required this.onClearDates,
  });

  final TextEditingController searchController;
  final String donationType;
  final DateTime? dateFrom;
  final DateTime? dateTo;
  final bool loading;
  final VoidCallback onSearch;
  final ValueChanged<String?> onTypeChanged;
  final VoidCallback onPickFrom;
  final VoidCallback onPickTo;
  final VoidCallback? onClearDates;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextField(
              controller: searchController,
              onSubmitted: (_) => onSearch(),
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                labelText: 'Search public records',
                hintText: 'Transaction, donor, or receiver',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: searchController.text.isEmpty
                    ? null
                    : IconButton(
                        tooltip: 'Clear search',
                        onPressed: () {
                          searchController.clear();
                          onSearch();
                        },
                        icon: const Icon(Icons.clear),
                      ),
              ),
            ),
            const SizedBox(height: 14),
            LayoutBuilder(
              builder: (context, constraints) {
                final wide = constraints.maxWidth >= 620;
                final type = DropdownButtonFormField<String>(
                  initialValue: donationType,
                  decoration: const InputDecoration(labelText: 'Donation type'),
                  items: const [
                    DropdownMenuItem(value: 'ALL', child: Text('All types')),
                    DropdownMenuItem(
                      value: 'CAMPAIGN',
                      child: Text('Campaign'),
                    ),
                    DropdownMenuItem(value: 'CHARITY', child: Text('Charity')),
                    DropdownMenuItem(
                      value: 'HELP_REQUEST',
                      child: Text('Help request'),
                    ),
                  ],
                  onChanged: loading ? null : onTypeChanged,
                );
                final dates = Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: loading ? null : onPickFrom,
                      icon: const Icon(Icons.calendar_today_outlined, size: 17),
                      label: Text(
                        dateFrom == null ? 'From date' : _shortDate(dateFrom!),
                      ),
                    ),
                    OutlinedButton.icon(
                      onPressed: loading ? null : onPickTo,
                      icon: const Icon(Icons.event_outlined, size: 17),
                      label: Text(
                        dateTo == null ? 'To date' : _shortDate(dateTo!),
                      ),
                    ),
                    if (onClearDates != null)
                      IconButton(
                        tooltip: 'Clear dates',
                        onPressed: loading ? null : onClearDates,
                        icon: const Icon(Icons.clear),
                      ),
                  ],
                );

                if (wide) {
                  return Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(child: type),
                      const SizedBox(width: 12),
                      Expanded(child: dates),
                      const SizedBox(width: 12),
                      FilledButton.icon(
                        onPressed: loading ? null : onSearch,
                        icon: const Icon(Icons.search),
                        label: const Text('Search'),
                      ),
                    ],
                  );
                }

                return Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    type,
                    const SizedBox(height: 12),
                    dates,
                    const SizedBox(height: 12),
                    FilledButton.icon(
                      onPressed: loading ? null : onSearch,
                      icon: const Icon(Icons.search),
                      label: const Text('Search'),
                    ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _LedgerEntryTile extends StatelessWidget {
  const _LedgerEntryTile({required this.entry, required this.onTap});

  final PublicLedgerEntry entry;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 14),
        child: Row(
          children: [
            CircleAvatar(
              backgroundColor: Theme.of(context).colorScheme.primaryContainer,
              child: Icon(
                Icons.receipt_long_outlined,
                color: Theme.of(context).colorScheme.onPrimaryContainer,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    entry.receiverDisplayName,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontWeight: FontWeight.w800),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${entry.donorDisplayName} · ${entry.transactionId}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: Colors.blueGrey.shade600,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 12),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  _money(entry.amount),
                  style: const TextStyle(
                    color: AppTheme.primary,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  _shortDate(entry.donatedAt ?? entry.createdAt),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ),
            const SizedBox(width: 6),
            const Icon(Icons.chevron_right),
          ],
        ),
      ),
    );
  }
}

class _PaginationControls extends StatelessWidget {
  const _PaginationControls({
    required this.page,
    required this.hasNext,
    required this.hasPrevious,
    required this.loading,
    required this.onPrevious,
    required this.onNext,
  });

  final int page;
  final bool hasNext;
  final bool hasPrevious;
  final bool loading;
  final VoidCallback onPrevious;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        IconButton(
          tooltip: 'Previous page',
          onPressed: !loading && hasPrevious ? onPrevious : null,
          icon: const Icon(Icons.chevron_left),
        ),
        Text('Page $page'),
        IconButton(
          tooltip: 'Next page',
          onPressed: !loading && hasNext ? onNext : null,
          icon: const Icon(Icons.chevron_right),
        ),
      ],
    );
  }
}

class _EmptyLedger extends StatelessWidget {
  const _EmptyLedger();

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(28),
      child: Column(
        children: [
          const Icon(Icons.receipt_long_outlined, size: 46),
          const SizedBox(height: 10),
          Text(
            'No public ledger entries found.',
            style: Theme.of(
              context,
            ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 6),
          const Text(
            'Try a different search term, type, or date range.',
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message, required this.isError});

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

String _money(double value) => 'INR ${value.toStringAsFixed(2)}';

String _shortDate(DateTime? value) {
  if (value == null) return 'Date pending';
  final day = value.day.toString().padLeft(2, '0');
  final month = value.month.toString().padLeft(2, '0');
  return '$day/$month/${value.year}';
}
