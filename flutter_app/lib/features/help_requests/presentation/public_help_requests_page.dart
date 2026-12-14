import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../data/help_request_repository.dart';

class PublicHelpRequestsPage extends ConsumerStatefulWidget {
  const PublicHelpRequestsPage({this.requestId, super.key});

  final int? requestId;

  @override
  ConsumerState<PublicHelpRequestsPage> createState() =>
      _PublicHelpRequestsPageState();
}

class _PublicHelpRequestsPageState
    extends ConsumerState<PublicHelpRequestsPage> {
  List<HelpRequestSummary> _requests = const [];
  HelpRequestSummary? _detail;
  String _search = '';
  String? _error;
  bool _loading = true;

  bool get _isDetail => widget.requestId != null;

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
      if (_isDetail) {
        final request = await ref
            .read(helpRequestRepositoryProvider)
            .loadPublicRequest(widget.requestId!);
        if (!mounted) return;
        setState(() {
          _detail = request;
          _loading = false;
        });
      } else {
        final requests = await ref
            .read(helpRequestRepositoryProvider)
            .loadPublicRequests();
        if (!mounted) return;
        setState(() {
          _requests = requests;
          _loading = false;
        });
      }
    } on HelpRequestFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isDetail) return _buildDetail(context);
    return _buildList(context);
  }

  Widget _buildList(BuildContext context) {
    final filtered = _requests.where((request) {
      final query = _search.trim().toLowerCase();
      if (query.isEmpty) return true;
      return [
        request.title,
        request.fullName,
        request.reason,
        request.category,
        request.city,
        request.state,
      ].whereType<String>().any((value) => value.toLowerCase().contains(query));
    }).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Verified help requests'),
        actions: [
          IconButton(
            tooltip: 'Refresh help requests',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && _requests.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 960),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Support people with verified needs',
                            style: Theme.of(context).textTheme.headlineMedium
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'These requests have been verified by HopeLedger. Donations remain subject to the payment capability enabled for this deployment.',
                            style: TextStyle(
                              color: Colors.blueGrey.shade700,
                              height: 1.45,
                            ),
                          ),
                          const SizedBox(height: 18),
                          TextField(
                            onChanged: (value) =>
                                setState(() => _search = value),
                            decoration: const InputDecoration(
                              prefixIcon: Icon(Icons.search),
                              labelText: 'Search requests',
                            ),
                          ),
                          const SizedBox(height: 20),
                          if (_error != null) ...[
                            _ErrorBanner(message: _error!),
                            const SizedBox(height: 18),
                          ],
                          if (filtered.isEmpty)
                            const _EmptyRequests()
                          else
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final columns = constraints.maxWidth >= 760
                                    ? 2
                                    : 1;
                                final width =
                                    (constraints.maxWidth -
                                        (columns - 1) * 18) /
                                    columns;
                                return Wrap(
                                  spacing: 18,
                                  runSpacing: 18,
                                  children: [
                                    for (final request in filtered)
                                      SizedBox(
                                        width: width,
                                        child: _RequestCard(request: request),
                                      ),
                                  ],
                                );
                              },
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

  Widget _buildDetail(BuildContext context) {
    final request = _detail;
    return Scaffold(
      appBar: AppBar(
        title: Text(request?.title ?? 'Help request'),
        actions: [
          IconButton(
            tooltip: 'Refresh request',
            onPressed: _loading ? null : _load,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && request == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null && request == null
          ? _ErrorView(message: _error!, onRetry: _load)
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
              children: [
                Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 720),
                    child: _DetailCard(request: request!),
                  ),
                ),
              ],
            ),
    );
  }
}

class _RequestCard extends StatelessWidget {
  const _RequestCard({required this.request});

  final HelpRequestSummary request;

  @override
  Widget build(BuildContext context) {
    final progress = (request.fundingPercentage / 100).clamp(0.0, 1.0);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                CircleAvatar(
                  backgroundColor: Theme.of(
                    context,
                  ).colorScheme.primaryContainer,
                  child: Icon(
                    request.isUrgent
                        ? Icons.priority_high
                        : Icons.volunteer_activism_outlined,
                    color: Theme.of(context).colorScheme.primary,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    request.title,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              _location(request),
              style: TextStyle(color: Colors.blueGrey.shade600),
            ),
            const SizedBox(height: 14),
            Text(
              request.reason?.trim().isNotEmpty == true
                  ? request.reason!
                  : 'A verified help request seeking community support.',
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(color: Colors.blueGrey.shade700, height: 1.45),
            ),
            const SizedBox(height: 16),
            _FundingProgress(request: request, progress: progress),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: () => context.go('/help-requests/${request.id}'),
                icon: const Icon(Icons.arrow_forward),
                label: const Text('View request'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _DetailCard extends StatelessWidget {
  const _DetailCard({required this.request});

  final HelpRequestSummary request;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(26),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  request.title,
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  _location(request),
                  style: const TextStyle(color: AppTheme.primary),
                ),
                if (request.fullName?.trim().isNotEmpty == true) ...[
                  const SizedBox(height: 8),
                  Text('For ${request.fullName}'),
                ],
                const SizedBox(height: 20),
                Text(
                  request.reason?.trim().isNotEmpty == true
                      ? request.reason!
                      : 'This verified help request has not added a public story yet.',
                  style: TextStyle(
                    color: Colors.blueGrey.shade700,
                    height: 1.55,
                  ),
                ),
                const SizedBox(height: 20),
                _FundingProgress(
                  request: request,
                  progress: (request.fundingPercentage / 100).clamp(0.0, 1.0),
                ),
                const SizedBox(height: 20),
                FilledButton.icon(
                  onPressed: request.canReceiveDonations && !request.isBlocked
                      ? () => context.push(
                          '/help-requests/${request.id}/donate',
                          extra: request,
                        )
                      : null,
                  icon: const Icon(Icons.volunteer_activism_outlined),
                  label: Text(
                    request.canReceiveDonations && !request.isBlocked
                        ? 'Donate to this request'
                        : 'Donations closed',
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        if (request.category != null || request.beneficiaryRelationship != null)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(22),
              child: Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  if (request.category != null)
                    Chip(label: Text(request.category!)),
                  if (request.beneficiaryRelationship != null)
                    Chip(label: Text(request.beneficiaryRelationship!)),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _FundingProgress extends StatelessWidget {
  const _FundingProgress({required this.request, required this.progress});

  final HelpRequestSummary request;
  final double progress;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.blueGrey.shade50,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('INR ${request.receivedAmount.toStringAsFixed(2)} received'),
              Text(
                '${request.fundingPercentage.toStringAsFixed(0)}%',
                style: const TextStyle(fontWeight: FontWeight.w800),
              ),
            ],
          ),
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(99),
            child: LinearProgressIndicator(value: progress, minHeight: 9),
          ),
          const SizedBox(height: 9),
          Align(
            alignment: Alignment.centerLeft,
            child: Text(
              'INR ${request.remainingAmount.toStringAsFixed(2)} remaining of INR ${request.requiredAmount.toStringAsFixed(2)}',
              style: TextStyle(color: Colors.blueGrey.shade700),
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyRequests extends StatelessWidget {
  const _EmptyRequests();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(34),
        child: Column(
          children: [
            const Icon(Icons.volunteer_activism_outlined, size: 52),
            const SizedBox(height: 14),
            Text(
              'No verified help requests found',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'New requests appear here after verification and publication.',
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Colors.red.shade50,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Text(message, style: TextStyle(color: Colors.red.shade800)),
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  const _ErrorView({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 16),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('Try again'),
            ),
          ],
        ),
      ),
    );
  }
}

String _location(HelpRequestSummary request) => [
  request.city,
  request.state,
].whereType<String>().where((value) => value.trim().isNotEmpty).join(', ');
