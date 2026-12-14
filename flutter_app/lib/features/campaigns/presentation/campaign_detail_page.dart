import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../data/campaign_management_repository.dart';
import '../data/campaign_models.dart';
import '../data/campaign_repository.dart';

class CampaignDetailPage extends ConsumerStatefulWidget {
  const CampaignDetailPage({
    required this.campaignId,
    this.initialCampaign,
    super.key,
  });

  final int campaignId;
  final CampaignSummary? initialCampaign;

  @override
  ConsumerState<CampaignDetailPage> createState() => _CampaignDetailPageState();
}

class _CampaignDetailPageState extends ConsumerState<CampaignDetailPage> {
  CampaignSummary? _campaign;
  CampaignUpdateSubscription? _subscription;
  String? _error;
  bool _loading = true;
  bool _subscriptionLoading = false;
  bool _reportLoading = false;
  int? _mediaReportAttachmentId;

  @override
  void initState() {
    super.initState();
    _campaign = widget.initialCampaign;
    _loadCampaign();
  }

  Future<void> _loadCampaign() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }

    try {
      final campaign =
          widget.initialCampaign ??
          await ref
              .read(campaignRepositoryProvider)
              .loadPublicCampaign(widget.campaignId);
      if (!mounted) return;
      setState(() {
        _campaign = campaign;
        _loading = false;
      });
      await _loadSubscription();
    } on CampaignFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  Future<void> _loadSubscription() async {
    try {
      final subscription = await ref
          .read(campaignManagementRepositoryProvider)
          .loadSubscription(widget.campaignId);
      if (mounted) setState(() => _subscription = subscription);
    } on CampaignManagementFailure {
      // Public campaign details remain available when the viewer is signed out.
    }
  }

  Future<void> _toggleSubscription() async {
    if (_subscriptionLoading) return;
    setState(() => _subscriptionLoading = true);
    try {
      final repository = ref.read(campaignManagementRepositoryProvider);
      final current = _subscription;
      if (current?.subscribed ?? false) {
        await repository.unsubscribeFromCampaign(widget.campaignId);
        if (mounted) {
          setState(
            () => _subscription = const CampaignUpdateSubscription(
              campaignId: 0,
              campaignTitle: '',
              charityName: '',
              subscribed: false,
              notifyPush: true,
            ),
          );
        }
      } else {
        final subscription = await repository.subscribeToCampaign(
          widget.campaignId,
        );
        if (mounted) setState(() => _subscription = subscription);
      }
    } on CampaignManagementFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    } finally {
      if (mounted) setState(() => _subscriptionLoading = false);
    }
  }

  Future<void> _togglePush(bool value) async {
    final current = _subscription;
    if (current == null || !current.subscribed || _subscriptionLoading) return;
    setState(() => _subscriptionLoading = true);
    try {
      final subscription = await ref
          .read(campaignManagementRepositoryProvider)
          .updateSubscription(widget.campaignId, notifyPush: value);
      if (mounted) setState(() => _subscription = subscription);
    } on CampaignManagementFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    } finally {
      if (mounted) setState(() => _subscriptionLoading = false);
    }
  }

  Future<void> _copyShareUrl() async {
    final campaign = _campaign;
    if (campaign == null) return;
    final shareUrl =
        campaign.shareUrl ?? '${Uri.base.origin}/campaigns/${campaign.id}';
    await Clipboard.setData(ClipboardData(text: shareUrl));
    if (!mounted) return;
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(const SnackBar(content: Text('Campaign link copied.')));
  }

  Future<void> _reportCampaign() async {
    if (_reportLoading) return;
    final result = await _showReportDialog();
    if (result == null || !mounted) return;
    setState(() => _reportLoading = true);
    try {
      await ref
          .read(campaignManagementRepositoryProvider)
          .reportCampaign(
            campaignId: widget.campaignId,
            reason: result.$1,
            details: result.$2,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Campaign report submitted for review.')),
      );
    } on CampaignManagementFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    } finally {
      if (mounted) setState(() => _reportLoading = false);
    }
  }

  Future<(String, String)?> _showReportDialog() async {
    var reason = 'MISLEADING';
    final detailsController = TextEditingController();
    final result = await showDialog<(String, String)>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Report campaign'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: reason,
                  decoration: const InputDecoration(labelText: 'Concern'),
                  items: const [
                    DropdownMenuItem(
                      value: 'FRAUD',
                      child: Text('Fraud or scam'),
                    ),
                    DropdownMenuItem(
                      value: 'MISLEADING',
                      child: Text('Misleading information'),
                    ),
                    DropdownMenuItem(
                      value: 'HARMFUL',
                      child: Text('Harmful or unsafe content'),
                    ),
                    DropdownMenuItem(
                      value: 'COPYRIGHT',
                      child: Text('Copyright concern'),
                    ),
                    DropdownMenuItem(
                      value: 'DUPLICATE',
                      child: Text('Duplicate campaign'),
                    ),
                    DropdownMenuItem(value: 'OTHER', child: Text('Other')),
                  ],
                  onChanged: (value) {
                    if (value != null) setDialogState(() => reason = value);
                  },
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: detailsController,
                  minLines: 4,
                  maxLines: 7,
                  maxLength: 2000,
                  decoration: const InputDecoration(
                    labelText: 'What should the review team know?',
                    hintText:
                        'Describe the concern without sharing sensitive payment data.',
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                final details = detailsController.text.trim();
                if (details.length < 10) return;
                Navigator.pop(dialogContext, (reason, details));
              },
              child: const Text('Submit report'),
            ),
          ],
        ),
      ),
    );
    detailsController.dispose();
    return result;
  }

  Future<void> _reportMedia(CampaignImpactAttachment attachment) async {
    if (_mediaReportAttachmentId != null) return;
    final controller = TextEditingController();
    final reason = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Request media takedown'),
        content: TextField(
          controller: controller,
          autofocus: true,
          minLines: 4,
          maxLines: 7,
          maxLength: 2000,
          decoration: const InputDecoration(
            labelText: 'Why should this media be removed?',
            hintText: 'Describe a consent, safety, or privacy concern.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final value = controller.text.trim();
              if (value.length < 10) return;
              Navigator.pop(dialogContext, value);
            },
            child: const Text('Submit request'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (reason == null || !mounted) return;
    setState(() => _mediaReportAttachmentId = attachment.id);
    try {
      await ref
          .read(campaignManagementRepositoryProvider)
          .requestMediaTakedown(attachmentId: attachment.id, reason: reason);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Media takedown request submitted.')),
      );
    } on CampaignManagementFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    } finally {
      if (mounted) setState(() => _mediaReportAttachmentId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final campaign = _campaign;

    return Scaffold(
      appBar: AppBar(title: Text(campaign?.title ?? 'Campaign details')),
      body: _loading && campaign == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null && campaign == null
          ? _ErrorView(message: _error!, onRetry: _loadCampaign)
          : RefreshIndicator(
              onRefresh: _loadCampaign,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 900),
                      child: _CampaignContent(
                        campaign: campaign!,
                        subscription: _subscription,
                        subscriptionLoading: _subscriptionLoading,
                        onToggleSubscription: _toggleSubscription,
                        onTogglePush: _togglePush,
                        onCopyShareUrl: _copyShareUrl,
                        reportLoading: _reportLoading,
                        onReport: _reportCampaign,
                        reportingAttachmentId: _mediaReportAttachmentId,
                        onReportMedia: _reportMedia,
                      ),
                    ),
                  ),
                ],
              ),
            ),
    );
  }
}

class _CampaignContent extends StatelessWidget {
  const _CampaignContent({
    required this.campaign,
    required this.subscription,
    required this.subscriptionLoading,
    required this.onToggleSubscription,
    required this.onTogglePush,
    required this.onCopyShareUrl,
    required this.reportLoading,
    required this.onReport,
    required this.reportingAttachmentId,
    required this.onReportMedia,
  });

  final CampaignSummary campaign;
  final CampaignUpdateSubscription? subscription;
  final bool subscriptionLoading;
  final VoidCallback onToggleSubscription;
  final ValueChanged<bool> onTogglePush;
  final VoidCallback onCopyShareUrl;
  final bool reportLoading;
  final VoidCallback onReport;
  final int? reportingAttachmentId;
  final ValueChanged<CampaignImpactAttachment> onReportMedia;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    CircleAvatar(
                      radius: 28,
                      backgroundColor: Theme.of(
                        context,
                      ).colorScheme.primaryContainer,
                      child: Icon(
                        Icons.campaign_outlined,
                        color: Theme.of(context).colorScheme.onPrimaryContainer,
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Text(
                        campaign.displayCharityName,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(
                              color: AppTheme.primary,
                              fontWeight: FontWeight.w800,
                            ),
                      ),
                    ),
                    Chip(
                      label: Text(campaign.status),
                      avatar: const Icon(Icons.verified_outlined, size: 17),
                    ),
                  ],
                ),
                const SizedBox(height: 22),
                Text(
                  campaign.title,
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 14),
                Text(
                  campaign.description.isEmpty
                      ? 'This campaign has not added a public description yet.'
                      : campaign.description,
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                    color: Colors.blueGrey.shade700,
                    height: 1.55,
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 18),
        FilledButton.icon(
          onPressed: () =>
              context.push('/campaigns/${campaign.id}/donate', extra: campaign),
          icon: const Icon(Icons.volunteer_activism_outlined),
          label: const Text('Donate with Razorpay'),
        ),
        const SizedBox(height: 10),
        OutlinedButton.icon(
          onPressed: onCopyShareUrl,
          icon: const Icon(Icons.share_outlined),
          label: const Text('Copy campaign link'),
        ),
        const SizedBox(height: 10),
        OutlinedButton.icon(
          onPressed: reportLoading ? null : onReport,
          icon: const Icon(Icons.flag_outlined),
          label: Text(reportLoading ? 'Submitting report…' : 'Report campaign'),
        ),
        const SizedBox(height: 10),
        if (subscription?.subscribed ?? false)
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.notifications_active_outlined),
                  title: const Text('Following campaign updates'),
                  subtitle: const Text(
                    'You will see new impact updates in your notifications.',
                  ),
                  trailing: OutlinedButton(
                    onPressed: subscriptionLoading
                        ? null
                        : onToggleSubscription,
                    child: const Text('Unfollow'),
                  ),
                ),
                SwitchListTile(
                  value: subscription!.notifyPush,
                  onChanged: subscriptionLoading ? null : onTogglePush,
                  title: const Text('Push notifications'),
                  subtitle: const Text('Also send new updates to this device.'),
                ),
              ],
            ),
          )
        else
          OutlinedButton.icon(
            onPressed: subscriptionLoading ? null : onToggleSubscription,
            icon: const Icon(Icons.notifications_none_outlined),
            label: const Text('Follow campaign updates'),
          ),
        const SizedBox(height: 18),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Funding progress',
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 16),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      '₹${campaign.collectedAmount.toStringAsFixed(2)} raised',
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
                const SizedBox(height: 10),
                Semantics(
                  label: 'Campaign funding progress',
                  value: '${campaign.progressPercent}% funded',
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(99),
                    child: LinearProgressIndicator(
                      minHeight: 11,
                      value: campaign.progressPercent / 100,
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  '₹${campaign.remainingAmount.toStringAsFixed(2)} remaining of ₹${campaign.goalAmount.toStringAsFixed(2)} goal',
                  style: TextStyle(color: Colors.blueGrey.shade700),
                ),
              ],
            ),
          ),
        ),
        if (campaign.impactUpdates.isNotEmpty) ...[
          const SizedBox(height: 18),
          _ImpactUpdatesSection(
            updates: campaign.impactUpdates,
            reportingAttachmentId: reportingAttachmentId,
            onReportMedia: onReportMedia,
          ),
        ],
        const SizedBox(height: 18),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Wrap(
              spacing: 28,
              runSpacing: 18,
              children: [
                _InfoItem(
                  label: 'Start date',
                  value: _date(campaign.startDate),
                  icon: Icons.calendar_today_outlined,
                ),
                _InfoItem(
                  label: 'End date',
                  value: _date(campaign.endDate),
                  icon: Icons.event_available_outlined,
                ),
                _InfoItem(
                  label: 'Campaign ID',
                  value: '#${campaign.id}',
                  icon: Icons.tag,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 18),
        Card(
          color: Theme.of(context).colorScheme.primaryContainer,
          child: Padding(
            padding: const EdgeInsets.all(22),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.lock_outline,
                  color: Theme.of(context).colorScheme.primary,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'This public campaign view is backed by the same verified campaign data used by the HopeLedger transparency workflow. Sign in to open the secure Razorpay donation checkout.',
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.onPrimaryContainer,
                      height: 1.45,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _ImpactUpdatesSection extends StatelessWidget {
  const _ImpactUpdatesSection({
    required this.updates,
    required this.reportingAttachmentId,
    required this.onReportMedia,
  });

  final List<CampaignImpactUpdate> updates;
  final int? reportingAttachmentId;
  final ValueChanged<CampaignImpactAttachment> onReportMedia;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Impact updates',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            Text(
              'Progress shared by the charity for this campaign.',
              style: TextStyle(color: Colors.blueGrey.shade700),
            ),
            const SizedBox(height: 16),
            for (var index = 0; index < updates.length; index++)
              _ImpactTimelineEntry(
                update: updates[index],
                isLast: index == updates.length - 1,
                reportingAttachmentId: reportingAttachmentId,
                onReportMedia: onReportMedia,
              ),
          ],
        ),
      ),
    );
  }
}

class _ImpactTimelineEntry extends StatelessWidget {
  const _ImpactTimelineEntry({
    required this.update,
    required this.isLast,
    required this.reportingAttachmentId,
    required this.onReportMedia,
  });

  final CampaignImpactUpdate update;
  final bool isLast;
  final int? reportingAttachmentId;
  final ValueChanged<CampaignImpactAttachment> onReportMedia;

  @override
  Widget build(BuildContext context) {
    final primary = Theme.of(context).colorScheme.primary;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          width: 28,
          child: Column(
            children: [
              Icon(Icons.check_circle, color: primary, size: 22),
              if (!isLast)
                Expanded(
                  child: Container(width: 2, color: primary.withAlpha(45)),
                ),
            ],
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Padding(
            padding: const EdgeInsets.only(bottom: 16),
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Text(
                            update.title,
                            style: Theme.of(context).textTheme.titleMedium
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                        ),
                        if (update.publishedAt != null)
                          Text(
                            _date(update.publishedAt),
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(update.description),
                    if (update.milestoneLabel.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Text(
                        '${update.milestoneLabel} · ${update.milestonePercent}%',
                        style: TextStyle(
                          color: primary,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 6),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(99),
                        child: LinearProgressIndicator(
                          minHeight: 7,
                          value: update.milestonePercent / 100,
                        ),
                      ),
                    ],
                    if (update.amountSpent != null) ...[
                      const SizedBox(height: 8),
                      Text(
                        '₹${update.amountSpent!.toStringAsFixed(2)} reported spent',
                        style: TextStyle(color: Colors.blueGrey.shade700),
                      ),
                    ],
                    if (update.attachments.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: update.attachments
                            .map(
                              (attachment) => Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Chip(
                                    avatar: Icon(
                                      attachment.isPhoto
                                          ? Icons.photo_outlined
                                          : Icons.receipt_long_outlined,
                                      size: 17,
                                    ),
                                    label: Text(
                                      attachment.caption.isEmpty
                                          ? attachment.attachmentType
                                          : attachment.caption,
                                    ),
                                  ),
                                  if (attachment.isPhoto)
                                    IconButton(
                                      tooltip: 'Report media privacy concern',
                                      onPressed:
                                          reportingAttachmentId == attachment.id
                                          ? null
                                          : () => onReportMedia(attachment),
                                      icon:
                                          reportingAttachmentId == attachment.id
                                          ? const SizedBox(
                                              width: 18,
                                              height: 18,
                                              child: CircularProgressIndicator(
                                                strokeWidth: 2,
                                              ),
                                            )
                                          : const Icon(Icons.flag_outlined),
                                    ),
                                ],
                              ),
                            )
                            .toList(),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _InfoItem extends StatelessWidget {
  const _InfoItem({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, color: AppTheme.primary),
        const SizedBox(width: 10),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: Theme.of(context).textTheme.bodySmall),
            const SizedBox(height: 3),
            Text(value, style: const TextStyle(fontWeight: FontWeight.w800)),
          ],
        ),
      ],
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

String _date(DateTime? value) {
  if (value == null) return 'Not provided';
  return '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
}
