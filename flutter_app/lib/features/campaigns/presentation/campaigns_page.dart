import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/localization/app_localizations.dart';
import '../data/campaign_models.dart';
import '../data/campaign_repository.dart';

class CampaignsPage extends ConsumerStatefulWidget {
  const CampaignsPage({super.key});

  @override
  ConsumerState<CampaignsPage> createState() => _CampaignsPageState();
}

class _CampaignsPageState extends ConsumerState<CampaignsPage> {
  final _searchController = TextEditingController();
  final _stateController = TextEditingController();
  List<CampaignSummary> _campaigns = const [];
  String? _error;
  bool _loading = true;
  bool _hasNext = false;
  bool _hasPrevious = false;
  int _page = 1;
  String _ordering = 'newest';

  @override
  void initState() {
    super.initState();
    _loadCampaigns();
  }

  @override
  void dispose() {
    _searchController.dispose();
    _stateController.dispose();
    super.dispose();
  }

  Future<void> _loadCampaigns({bool showLoading = true, int? page}) async {
    if (showLoading && mounted) setState(() => _loading = true);

    try {
      final requestedPage = page ?? _page;
      final data = await ref
          .read(campaignRepositoryProvider)
          .loadPublicCampaignPage(
            page: requestedPage,
            search: _searchController.text,
            state: _stateController.text,
            ordering: _ordering,
          );
      if (!mounted) return;
      setState(() {
        _campaigns = data.campaigns;
        _page = requestedPage;
        _hasNext = data.hasNext;
        _hasPrevious = data.hasPrevious;
        _error = null;
        _loading = false;
      });
    } on CampaignFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  Future<void> _applyFilters() async {
    if (mounted) setState(() => _page = 1);
    await _loadCampaigns(page: 1);
  }

  @override
  Widget build(BuildContext context) {
    final campaigns = _campaigns;
    final l10n = context.l10n;

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('public_campaigns')),
        actions: [
          IconButton(
            tooltip: l10n.t('refresh_campaigns'),
            onPressed: _loading
                ? null
                : () => _loadCampaigns(showLoading: false),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _loadCampaigns(showLoading: false),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 36),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Support verified campaigns with a clear goal.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Explore active campaigns from approved charities and review how much each campaign has collected.',
                      style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    const SizedBox(height: 20),
                    TextField(
                      controller: _searchController,
                      onSubmitted: (_) => _applyFilters(),
                      textInputAction: TextInputAction.search,
                      decoration: InputDecoration(
                        labelText: l10n.t('search_campaigns'),
                        hintText: 'Campaign title, description, or charity',
                        prefixIcon: const Icon(Icons.search),
                        suffixIcon: _searchController.text.isEmpty
                            ? null
                            : IconButton(
                                tooltip: l10n.t('clear_search'),
                                onPressed: () {
                                  _searchController.clear();
                                  _applyFilters();
                                },
                                icon: const Icon(Icons.clear),
                              ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _stateController,
                            onSubmitted: (_) => _applyFilters(),
                            decoration: InputDecoration(
                              labelText: l10n.t('filter_by_state'),
                              hintText: 'For example, Uttar Pradesh',
                              prefixIcon: const Icon(
                                Icons.location_on_outlined,
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            initialValue: _ordering,
                            decoration: InputDecoration(
                              labelText: l10n.t('sort_campaigns'),
                            ),
                            items: [
                              DropdownMenuItem(
                                value: 'newest',
                                child: Text(l10n.t('newest')),
                              ),
                              DropdownMenuItem(
                                value: 'progress',
                                child: Text(l10n.t('most_raised')),
                              ),
                              DropdownMenuItem(
                                value: 'goal',
                                child: Text(l10n.t('largest_goal')),
                              ),
                              DropdownMenuItem(
                                value: 'oldest',
                                child: Text(l10n.t('oldest')),
                              ),
                            ],
                            onChanged: (value) {
                              if (value == null) return;
                              setState(() => _ordering = value);
                              _applyFilters();
                            },
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 22),
                    if (_loading && _campaigns.isEmpty)
                      const _LoadingState()
                    else if (_error != null && _campaigns.isEmpty)
                      _ErrorState(
                        message: _error!,
                        onRetry: () => _loadCampaigns(),
                      )
                    else if (campaigns.isEmpty)
                      const _EmptyState()
                    else
                      LayoutBuilder(
                        builder: (context, constraints) {
                          final columns = constraints.maxWidth >= 760 ? 2 : 1;
                          return GridView.builder(
                            shrinkWrap: true,
                            physics: const NeverScrollableScrollPhysics(),
                            itemCount: campaigns.length,
                            gridDelegate:
                                SliverGridDelegateWithFixedCrossAxisCount(
                                  crossAxisCount: columns,
                                  crossAxisSpacing: 16,
                                  mainAxisSpacing: 16,
                                  mainAxisExtent: 390,
                                ),
                            itemBuilder: (context, index) => _CampaignCard(
                              campaign: campaigns[index],
                              onTap: () => context.push(
                                '/campaigns/${campaigns[index].id}',
                                extra: campaigns[index],
                              ),
                            ),
                          );
                        },
                      ),
                    if (campaigns.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      _CampaignPagination(
                        page: _page,
                        hasNext: _hasNext,
                        hasPrevious: _hasPrevious,
                        loading: _loading,
                        onPrevious: () => _loadCampaigns(page: _page - 1),
                        onNext: () => _loadCampaigns(page: _page + 1),
                      ),
                    ],
                    if (_error != null && _campaigns.isNotEmpty) ...[
                      const SizedBox(height: 14),
                      Text(
                        _error!,
                        textAlign: TextAlign.center,
                        style: TextStyle(color: Colors.red.shade700),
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

class _CampaignPagination extends StatelessWidget {
  const _CampaignPagination({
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
    final l10n = context.l10n;
    return Row(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        IconButton(
          tooltip: l10n.t('previous_page'),
          onPressed: !loading && hasPrevious ? onPrevious : null,
          icon: const Icon(Icons.chevron_left),
        ),
        Text(l10n.format('page_number', {'page': page})),
        IconButton(
          tooltip: l10n.t('next_page'),
          onPressed: !loading && hasNext ? onNext : null,
          icon: const Icon(Icons.chevron_right),
        ),
      ],
    );
  }
}

class _CampaignCard extends StatelessWidget {
  const _CampaignCard({required this.campaign, required this.onTap});

  final CampaignSummary campaign;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      container: true,
      button: true,
      label:
          '${campaign.title}. ${campaign.displayCharityName}. ${campaign.progressPercent}% funded.',
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    CircleAvatar(
                      radius: 24,
                      backgroundColor: Theme.of(
                        context,
                      ).colorScheme.primaryContainer,
                      child: Icon(
                        Icons.campaign_outlined,
                        color: Theme.of(context).colorScheme.onPrimaryContainer,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        campaign.displayCharityName,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(context).textTheme.labelLarge?.copyWith(
                          color: Colors.blueGrey.shade700,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                    const Icon(Icons.arrow_forward, size: 18),
                  ],
                ),
                const SizedBox(height: 16),
                Text(
                  campaign.title,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 10),
                Expanded(
                  child: Text(
                    campaign.description.isEmpty
                        ? 'This campaign has not added a public description yet.'
                        : campaign.description,
                    maxLines: 4,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      color: Colors.blueGrey.shade700,
                      height: 1.45,
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      '₹${campaign.collectedAmount.toStringAsFixed(0)} raised',
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                    Text(
                      '${campaign.progressPercent}%',
                      style: TextStyle(
                        color: Theme.of(context).colorScheme.primary,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Semantics(
                  label: 'Campaign funding progress',
                  value: '${campaign.progressPercent}% funded',
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(99),
                    child: LinearProgressIndicator(
                      minHeight: 9,
                      value: campaign.progressPercent / 100,
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Goal ₹${campaign.goalAmount.toStringAsFixed(0)}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: Colors.blueGrey.shade600,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _LoadingState extends StatelessWidget {
  const _LoadingState();

  @override
  Widget build(BuildContext context) {
    return const Padding(
      padding: EdgeInsets.symmetric(vertical: 72),
      child: Center(child: CircularProgressIndicator()),
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          children: [
            Icon(
              Icons.campaign_outlined,
              size: 44,
              color: Colors.blueGrey.shade400,
            ),
            const SizedBox(height: 12),
            Text(
              'No public campaigns found.',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            const Text(
              'Try another search or check back after new campaigns are approved.',
            ),
          ],
        ),
      ),
    );
  }
}

class _ErrorState extends StatelessWidget {
  const _ErrorState({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          children: [
            Icon(Icons.cloud_off, size: 44, color: Colors.red.shade400),
            const SizedBox(height: 12),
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
