import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../data/campaign_management_repository.dart';
import '../data/campaign_models.dart';

class CharityCampaignsPage extends ConsumerStatefulWidget {
  const CharityCampaignsPage({super.key});

  @override
  ConsumerState<CharityCampaignsPage> createState() =>
      _CharityCampaignsPageState();
}

class _CharityCampaignsPageState extends ConsumerState<CharityCampaignsPage> {
  final _searchController = TextEditingController();
  List<CampaignSummary> _campaigns = const [];
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadCampaigns);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadCampaigns({bool showLoading = true}) async {
    if (showLoading && mounted) setState(() => _loading = true);
    try {
      final campaigns = await ref
          .read(campaignManagementRepositoryProvider)
          .loadMyCampaigns();
      if (!mounted) return;
      setState(() {
        _campaigns = campaigns;
        _error = null;
        _loading = false;
      });
    } on CampaignManagementFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  List<CampaignSummary> get _filteredCampaigns {
    final query = _searchController.text.trim().toLowerCase();
    if (query.isEmpty) return _campaigns;
    return _campaigns.where((campaign) {
      return [
        campaign.title,
        campaign.description,
        campaign.status,
      ].join(' ').toLowerCase().contains(query);
    }).toList();
  }

  Future<void> _openCreate() async {
    await context.push('/charity/campaigns/create');
    if (mounted) await _loadCampaigns(showLoading: false);
  }

  Future<void> _openEdit(CampaignSummary campaign) async {
    if (!campaign.canEdit) return;
    await context.push('/charity/campaigns/${campaign.id}/edit');
    if (mounted) await _loadCampaigns(showLoading: false);
  }

  @override
  Widget build(BuildContext context) {
    final campaigns = _filteredCampaigns;
    final pending = _campaigns.where((item) => item.status == 'PENDING').length;
    final active = _campaigns.where((item) => item.isActive).length;
    final collected = _campaigns.fold<double>(
      0,
      (total, item) => total + item.collectedAmount,
    );

    return Scaffold(
      appBar: AppBar(
        title: const Text('My campaigns'),
        actions: [
          IconButton(
            tooltip: 'Refresh campaigns',
            onPressed: _loading
                ? null
                : () => _loadCampaigns(showLoading: false),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openCreate,
        icon: const Icon(Icons.add),
        label: const Text('New campaign'),
      ),
      body: RefreshIndicator(
        onRefresh: () => _loadCampaigns(showLoading: false),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 100),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Create and track your charity campaigns.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Campaigns are submitted for review before they become visible in the public directory.',
                      style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                        color: Colors.blueGrey.shade700,
                        height: 1.45,
                      ),
                    ),
                    const SizedBox(height: 20),
                    _SummaryRow(
                      total: _campaigns.length,
                      pending: pending,
                      active: active,
                      collected: collected,
                    ),
                    const SizedBox(height: 18),
                    TextField(
                      controller: _searchController,
                      onChanged: (_) => setState(() {}),
                      decoration: InputDecoration(
                        labelText: 'Search my campaigns',
                        hintText: 'Title, description, or status',
                        prefixIcon: const Icon(Icons.search),
                        suffixIcon: _searchController.text.isEmpty
                            ? null
                            : IconButton(
                                tooltip: 'Clear search',
                                onPressed: () {
                                  _searchController.clear();
                                  setState(() {});
                                },
                                icon: const Icon(Icons.clear),
                              ),
                      ),
                    ),
                    const SizedBox(height: 20),
                    if (_loading && _campaigns.isEmpty)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 72),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (_error != null && _campaigns.isEmpty)
                      _MessageState(message: _error!, onRetry: _loadCampaigns)
                    else if (campaigns.isEmpty)
                      _EmptyState(onCreate: _openCreate)
                    else
                      ...campaigns.map(
                        (campaign) => Padding(
                          padding: const EdgeInsets.only(bottom: 14),
                          child: _CampaignManagementCard(
                            campaign: campaign,
                            onEdit: campaign.canEdit
                                ? () => _openEdit(campaign)
                                : null,
                            onImpact: campaign.status == 'ACTIVE' ||
                                    campaign.status == 'COMPLETED'
                                ? () => context.push(
                                      '/charity/campaigns/${campaign.id}/impact-updates',
                                    )
                                : null,
                          ),
                        ),
                      ),
                    if (_error != null && _campaigns.isNotEmpty) ...[
                      const SizedBox(height: 4),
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

class _SummaryRow extends StatelessWidget {
  const _SummaryRow({
    required this.total,
    required this.pending,
    required this.active,
    required this.collected,
  });

  final int total;
  final int pending;
  final int active;
  final double collected;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 720 ? 4 : 2;
        final width = (constraints.maxWidth - ((columns - 1) * 12)) / columns;
        final items = [
          ('Total', '$total', Icons.campaign_outlined),
          ('Pending review', '$pending', Icons.pending_actions_outlined),
          ('Active', '$active', Icons.public_outlined),
          (
            'Collected',
            '₹${collected.toStringAsFixed(0)}',
            Icons.payments_outlined,
          ),
        ];
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final item in items)
              SizedBox(
                width: width,
                child: Card(
                  margin: EdgeInsets.zero,
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        Icon(
                          item.$3,
                          color: Theme.of(context).colorScheme.primary,
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                item.$1,
                                style: Theme.of(context).textTheme.bodySmall,
                              ),
                              const SizedBox(height: 3),
                              Text(
                                item.$2,
                                style: Theme.of(context).textTheme.titleMedium
                                    ?.copyWith(fontWeight: FontWeight.w800),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _CampaignManagementCard extends StatelessWidget {
  const _CampaignManagementCard({
    required this.campaign,
    this.onEdit,
    this.onImpact,
  });

  final CampaignSummary campaign;
  final VoidCallback? onEdit;
  final VoidCallback? onImpact;

  @override
  Widget build(BuildContext context) {
    final statusColor = _statusColor(campaign.status);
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
                    campaign.title,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                _StatusPill(status: campaign.status, color: statusColor),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              campaign.description.isEmpty
                  ? 'No campaign description added yet.'
                  : campaign.description,
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(color: Colors.blueGrey.shade700, height: 1.45),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  '₹${campaign.collectedAmount.toStringAsFixed(0)} collected',
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                Text(
                  '${campaign.progressPercent}% of ₹${campaign.goalAmount.toStringAsFixed(0)}',
                  style: TextStyle(
                    color: Theme.of(context).colorScheme.primary,
                    fontWeight: FontWeight.w700,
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
            const SizedBox(height: 14),
            Wrap(
              spacing: 14,
              runSpacing: 6,
              children: [
                _MetaText(
                  icon: Icons.calendar_today_outlined,
                  text: _dateRange(campaign),
                ),
                _MetaText(
                  icon: Icons.visibility_outlined,
                  text: campaign.isPublic ? 'Public' : 'Private until approved',
                ),
              ],
            ),
            if (campaign.status == 'REJECTED') ...[
              const SizedBox(height: 12),
              Text(
                'Update this campaign and submit it again for review.',
                style: TextStyle(
                  color: Colors.orange.shade800,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
            if (onEdit != null || onImpact != null) ...[
              const SizedBox(height: 16),
              Wrap(
                alignment: WrapAlignment.end,
                spacing: 10,
                runSpacing: 10,
                children: [
                  if (onImpact != null)
                    OutlinedButton.icon(
                      onPressed: onImpact,
                      icon: const Icon(Icons.auto_awesome_outlined),
                      label: const Text('Impact updates'),
                    ),
                  if (onEdit != null)
                    OutlinedButton.icon(
                      onPressed: onEdit,
                      icon: const Icon(Icons.edit_outlined),
                      label: Text(
                        campaign.status == 'REJECTED'
                            ? 'Fix and resubmit'
                            : 'Edit campaign',
                      ),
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

class _StatusPill extends StatelessWidget {
  const _StatusPill({required this.status, required this.color});

  final String status;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .12),
        borderRadius: BorderRadius.circular(99),
      ),
      child: Text(
        _statusLabel(status),
        style: TextStyle(color: color, fontWeight: FontWeight.w800),
      ),
    );
  }
}

class _MetaText extends StatelessWidget {
  const _MetaText({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 16, color: Colors.blueGrey.shade600),
        const SizedBox(width: 5),
        Text(text, style: TextStyle(color: Colors.blueGrey.shade700)),
      ],
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.onCreate});

  final VoidCallback onCreate;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          children: [
            Icon(
              Icons.campaign_outlined,
              size: 48,
              color: Colors.blueGrey.shade400,
            ),
            const SizedBox(height: 12),
            Text(
              'No campaigns yet',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            const Text(
              'Create your first campaign and send it to the review queue.',
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: onCreate,
              icon: const Icon(Icons.add),
              label: const Text('Create campaign'),
            ),
          ],
        ),
      ),
    );
  }
}

class _MessageState extends StatelessWidget {
  const _MessageState({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          children: [
            Icon(Icons.cloud_off, size: 46, color: Colors.red.shade400),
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

Color _statusColor(String status) {
  switch (status) {
    case 'ACTIVE':
      return Colors.green.shade700;
    case 'REJECTED':
      return Colors.red.shade700;
    case 'PAUSED':
      return Colors.orange.shade800;
    default:
      return Colors.blue.shade700;
  }
}

String _statusLabel(String status) {
  switch (status) {
    case 'ACTIVE':
      return 'Active';
    case 'REJECTED':
      return 'Needs changes';
    case 'PAUSED':
      return 'Paused';
    case 'COMPLETED':
      return 'Completed';
    default:
      return 'Pending review';
  }
}

String _dateRange(CampaignSummary campaign) {
  final start = campaign.startDate;
  final end = campaign.endDate;
  if (start == null && end == null) return 'No dates set';
  if (start == null) return 'Ends ${_formatDate(end!)}';
  if (end == null) return 'Starts ${_formatDate(start)}';
  return '${_formatDate(start)} – ${_formatDate(end)}';
}

String _formatDate(DateTime value) =>
    '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
