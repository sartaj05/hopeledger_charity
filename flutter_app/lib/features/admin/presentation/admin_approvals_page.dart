import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../campaigns/data/campaign_models.dart';
import '../data/admin_models.dart';
import '../data/admin_repository.dart';

class AdminApprovalsPage extends ConsumerStatefulWidget {
  const AdminApprovalsPage({super.key});

  @override
  ConsumerState<AdminApprovalsPage> createState() => _AdminApprovalsPageState();
}

class _AdminApprovalsPageState extends ConsumerState<AdminApprovalsPage> {
  CharityApprovalData? _charities;
  CampaignApprovalData? _campaigns;
  List<CampaignContentReport> _campaignReports = const [];
  List<MediaTakedownRequest> _mediaTakedowns = const [];
  List<HelpRequestApprovalRecord> _helpRequests = const [];
  int _queueIndex = 0;
  String _charityStatus = 'PENDING';
  String _campaignStatus = 'PENDING';
  String _campaignReportStatus = 'OPEN';
  String _mediaTakedownStatus = 'OPEN';
  String? _error;
  bool _loading = true;
  String? _actionKey;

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
        repository.loadCharityApprovals(),
        repository.loadCampaignApprovals(),
        repository.loadPendingHelpRequests(),
        repository.loadCampaignContentReports(status: _campaignReportStatus),
        repository.loadMediaTakedownRequests(status: _mediaTakedownStatus),
      ]);
      if (!mounted) return;
      setState(() {
        _charities = values[0] as CharityApprovalData;
        _campaigns = values[1] as CampaignApprovalData;
        _helpRequests = values[2] as List<HelpRequestApprovalRecord>;
        _campaignReports = values[3] as List<CampaignContentReport>;
        _mediaTakedowns = values[4] as List<MediaTakedownRequest>;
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

  Future<void> _approveCharity(CharityApprovalRecord record) async {
    await _runAction(
      'charity-${record.id}',
      () => ref.read(adminRepositoryProvider).approveCharity(record.id),
      'Charity registration approved.',
    );
  }

  Future<void> _rejectCharity(CharityApprovalRecord record) async {
    final reason = await _askReason('Reject charity registration');
    if (reason == null || !mounted) return;
    await _runAction(
      'charity-${record.id}',
      () => ref.read(adminRepositoryProvider).rejectCharity(record.id, reason),
      'Charity registration rejected.',
    );
  }

  Future<void> _configureFCRA(CharityApprovalRecord record) async {
    final charityId = record.charityProfileId;
    if (charityId == null) return;

    final registrationController = TextEditingController(
      text: record.fcraRegistrationNumber,
    );
    final priorPermissionController = TextEditingController(
      text: record.fcraPriorPermissionReference,
    );
    var selectedStatus = record.fcraStatus;
    var acceptsForeign = record.acceptsForeignDonations;

    final result = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text('FCRA controls · ${record.organizationName}'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: selectedStatus,
                  decoration: const InputDecoration(labelText: 'FCRA status'),
                  items: const [
                    DropdownMenuItem(
                      value: 'NOT_APPLICABLE',
                      child: Text('Not applicable'),
                    ),
                    DropdownMenuItem(
                      value: 'PENDING',
                      child: Text('Pending review'),
                    ),
                    DropdownMenuItem(
                      value: 'REGISTERED',
                      child: Text('FCRA registered'),
                    ),
                    DropdownMenuItem(
                      value: 'PRIOR_PERMISSION',
                      child: Text('Prior permission'),
                    ),
                    DropdownMenuItem(
                      value: 'SUSPENDED',
                      child: Text('Suspended'),
                    ),
                  ],
                  onChanged: (value) {
                    if (value != null) {
                      setDialogState(() => selectedStatus = value);
                    }
                  },
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: registrationController,
                  decoration: const InputDecoration(
                    labelText: 'FCRA registration number',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: priorPermissionController,
                  decoration: const InputDecoration(
                    labelText: 'Prior permission reference',
                  ),
                ),
                SwitchListTile.adaptive(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Accept foreign contributions'),
                  value: acceptsForeign,
                  onChanged: (value) =>
                      setDialogState(() => acceptsForeign = value),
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
              onPressed: () => Navigator.pop(dialogContext, {
                'status': selectedStatus,
                'registration_number': registrationController.text,
                'prior_permission_reference': priorPermissionController.text,
                'accepts_foreign_donations': acceptsForeign,
              }),
              child: const Text('Save controls'),
            ),
          ],
        ),
      ),
    );
    registrationController.dispose();
    priorPermissionController.dispose();
    if (result == null || !mounted) return;

    await _runAction(
      'fcra-${record.id}',
      () => ref
          .read(adminRepositoryProvider)
          .updateCharityFCRA(
            charityId,
            status: result['status'] as String,
            registrationNumber: result['registration_number'] as String,
            priorPermissionReference:
                result['prior_permission_reference'] as String,
            acceptsForeignDonations:
                result['accepts_foreign_donations'] as bool,
          ),
      'FCRA controls updated.',
    );
  }

  Future<void> _approveCampaign(CampaignSummary campaign) async {
    await _runAction(
      'campaign-${campaign.id}',
      () => ref.read(adminRepositoryProvider).approveCampaign(campaign.id),
      'Campaign approved and made public.',
    );
  }

  Future<void> _rejectCampaign(CampaignSummary campaign) async {
    await _runAction(
      'campaign-${campaign.id}',
      () => ref.read(adminRepositoryProvider).rejectCampaign(campaign.id),
      'Campaign rejected.',
    );
  }

  Future<void> _reviewCampaignReport(
    CampaignContentReport report,
    String nextStatus,
  ) async {
    final note = nextStatus == 'UNDER_REVIEW'
        ? ''
        : await _askReason(
            nextStatus == 'ACTIONED'
                ? 'Take down campaign and close report'
                : 'Dismiss campaign report',
          );
    if (note == null && nextStatus != 'UNDER_REVIEW' || !mounted) return;
    await _runAction(
      'campaign-report-${report.id}',
      () => ref
          .read(adminRepositoryProvider)
          .reviewCampaignContentReport(
            report.id,
            status: nextStatus,
            reviewerNote: note ?? '',
          ),
      nextStatus == 'ACTIONED'
          ? 'Campaign taken down and report closed.'
          : nextStatus == 'DISMISSED'
          ? 'Campaign report dismissed.'
          : 'Campaign report moved to review.',
    );
  }

  Future<void> _reviewMediaTakedown(
    MediaTakedownRequest request,
    String nextStatus,
  ) async {
    final note = nextStatus == 'UNDER_REVIEW'
        ? ''
        : await _askReason(
            nextStatus == 'REMOVED'
                ? 'Remove media and close request'
                : 'Dismiss media takedown request',
          );
    if ((note == null && nextStatus != 'UNDER_REVIEW') || !mounted) return;
    await _runAction(
      'media-takedown-${request.id}',
      () => ref
          .read(adminRepositoryProvider)
          .reviewMediaTakedown(
            request.id,
            status: nextStatus,
            reviewerNote: note ?? '',
          ),
      nextStatus == 'REMOVED'
          ? 'Media removed and request closed.'
          : nextStatus == 'DISMISSED'
          ? 'Media takedown request dismissed.'
          : 'Media takedown request moved to review.',
    );
  }

  Future<void> _verifyHelpRequest(HelpRequestApprovalRecord request) async {
    await _runAction(
      'help-${request.id}',
      () => ref.read(adminRepositoryProvider).verifyHelpRequest(request.id),
      'Help request verified.',
    );
  }

  Future<void> _rejectHelpRequest(HelpRequestApprovalRecord request) async {
    final reason = await _askReason('Reject help request');
    if (reason == null || !mounted) return;
    await _runAction(
      'help-${request.id}',
      () => ref
          .read(adminRepositoryProvider)
          .rejectHelpRequest(request.id, reason),
      'Help request rejected.',
    );
  }

  Future<void> _runAction(
    String key,
    Future<void> Function() action,
    String success,
  ) async {
    setState(() {
      _actionKey = key;
      _error = null;
    });
    try {
      await action();
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(success)));
      await _load();
    } on AdminFailure catch (error) {
      if (!mounted) return;
      setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _actionKey = null);
    }
  }

  Future<String?> _askReason(String title) async {
    final controller = TextEditingController();
    final reason = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: TextField(
          controller: controller,
          autofocus: true,
          minLines: 3,
          maxLines: 6,
          decoration: const InputDecoration(
            labelText: 'Reason',
            hintText: 'Explain what needs attention before resubmission.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final value = controller.text.trim();
              if (value.isNotEmpty) Navigator.pop(context, value);
            },
            child: const Text('Continue'),
          ),
        ],
      ),
    );
    controller.dispose();
    return reason;
  }

  @override
  Widget build(BuildContext context) {
    final charities = _charities;
    final campaigns = _campaigns;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Approval queues'),
        actions: [
          IconButton(
            tooltip: 'Refresh queues',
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
                child: _loading && charities == null
                    ? const Padding(
                        padding: EdgeInsets.symmetric(vertical: 96),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Protected review queues',
                            style: Theme.of(context).textTheme.headlineSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Approve only records that satisfy the existing backend verification rules.',
                            style: TextStyle(
                              color: Colors.blueGrey.shade700,
                              height: 1.45,
                            ),
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 16),
                            _ErrorBanner(message: _error!, onRetry: _load),
                          ],
                          const SizedBox(height: 18),
                          _QueueSelector(
                            index: _queueIndex,
                            onChanged: (value) =>
                                setState(() => _queueIndex = value),
                          ),
                          const SizedBox(height: 18),
                          if (_queueIndex == 0 && charities != null)
                            _CharityQueue(
                              data: charities,
                              status: _charityStatus,
                              actionKey: _actionKey,
                              onStatusChanged: (value) =>
                                  setState(() => _charityStatus = value),
                              onApprove: _approveCharity,
                              onReject: _rejectCharity,
                              onFCRA: _configureFCRA,
                            )
                          else if (_queueIndex == 1 && campaigns != null)
                            _CampaignQueue(
                              data: campaigns,
                              status: _campaignStatus,
                              actionKey: _actionKey,
                              onStatusChanged: (value) =>
                                  setState(() => _campaignStatus = value),
                              onApprove: _approveCampaign,
                              onReject: _rejectCampaign,
                            )
                          else if (_queueIndex == 2)
                            _HelpRequestQueue(
                              requests: _helpRequests,
                              actionKey: _actionKey,
                              onVerify: _verifyHelpRequest,
                              onReject: _rejectHelpRequest,
                            )
                          else if (_queueIndex == 3)
                            _CampaignReportQueue(
                              reports: _campaignReports,
                              status: _campaignReportStatus,
                              actionKey: _actionKey,
                              onStatusChanged: (value) async {
                                setState(() => _campaignReportStatus = value);
                                await _load();
                              },
                              onReview: _reviewCampaignReport,
                            )
                          else
                            _MediaTakedownQueue(
                              requests: _mediaTakedowns,
                              status: _mediaTakedownStatus,
                              actionKey: _actionKey,
                              onStatusChanged: (value) async {
                                setState(() => _mediaTakedownStatus = value);
                                await _load();
                              },
                              onReview: _reviewMediaTakedown,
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

class _QueueSelector extends StatelessWidget {
  const _QueueSelector({required this.index, required this.onChanged});

  final int index;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    final labels = [
      'Charities',
      'Campaigns',
      'Help requests',
      'Campaign reports',
      'Media takedowns',
    ];
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        for (var i = 0; i < labels.length; i++)
          ChoiceChip(
            label: Text(labels[i]),
            selected: index == i,
            onSelected: (_) => onChanged(i),
          ),
      ],
    );
  }
}

class _CharityQueue extends StatelessWidget {
  const _CharityQueue({
    required this.data,
    required this.status,
    required this.actionKey,
    required this.onStatusChanged,
    required this.onApprove,
    required this.onReject,
    required this.onFCRA,
  });

  final CharityApprovalData data;
  final String status;
  final String? actionKey;
  final ValueChanged<String> onStatusChanged;
  final ValueChanged<CharityApprovalRecord> onApprove;
  final ValueChanged<CharityApprovalRecord> onReject;
  final ValueChanged<CharityApprovalRecord> onFCRA;

  @override
  Widget build(BuildContext context) {
    final records = switch (status) {
      'APPROVED' => data.approved,
      'REJECTED' => data.rejected,
      _ => data.pending,
    };
    return _QueuePanel(
      title: 'Charity registrations',
      subtitle:
          '${data.summaryValue('pending_count')} pending · ${data.summaryValue('approved_count')} approved · ${data.summaryValue('rejected_count')} rejected',
      filters: [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
      ],
      selectedFilter: status,
      onFilterChanged: onStatusChanged,
      emptyText: 'No charity registrations in this queue.',
      children: [
        for (final record in records)
          _ApprovalCard(
            title: record.organizationName,
            subtitle: '${record.email} · ${record.location}',
            details: [
              'Account: ${record.username}',
              'Registration: ${record.registrationNumber ?? 'Not provided'}',
              'Profile: ${record.profileStatus}',
              'FCRA: ${record.fcraStatus}${record.acceptsForeignDonations ? ' · foreign enabled' : ''}',
            ],
            status: record.status,
            icon: Icons.business_outlined,
            actions: [
              if (record.charityProfileId != null)
                OutlinedButton(
                  onPressed: actionKey == 'fcra-${record.id}'
                      ? null
                      : () => onFCRA(record),
                  child: const Text('FCRA'),
                ),
              if (record.status == 'PENDING') ...[
                OutlinedButton(
                  onPressed: actionKey == 'charity-${record.id}'
                      ? null
                      : () => onReject(record),
                  child: const Text('Reject'),
                ),
                FilledButton(
                  onPressed: actionKey == 'charity-${record.id}'
                      ? null
                      : () => onApprove(record),
                  child: const Text('Approve'),
                ),
              ],
            ],
          ),
      ],
    );
  }
}

class _CampaignQueue extends StatelessWidget {
  const _CampaignQueue({
    required this.data,
    required this.status,
    required this.actionKey,
    required this.onStatusChanged,
    required this.onApprove,
    required this.onReject,
  });

  final CampaignApprovalData data;
  final String status;
  final String? actionKey;
  final ValueChanged<String> onStatusChanged;
  final ValueChanged<CampaignSummary> onApprove;
  final ValueChanged<CampaignSummary> onReject;

  @override
  Widget build(BuildContext context) {
    final records = switch (status) {
      'ACTIVE' => data.active,
      'REJECTED' => data.rejected,
      'COMPLETED' => data.completed,
      _ => data.pending,
    };
    return _QueuePanel(
      title: 'Campaign approvals',
      subtitle:
          '${data.summaryValue('pending_count')} pending · ${data.summaryValue('active_count')} active · ${data.summaryValue('rejected_count')} rejected',
      filters: const [
        ('PENDING', 'Pending'),
        ('ACTIVE', 'Active'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
      ],
      selectedFilter: status,
      onFilterChanged: onStatusChanged,
      emptyText: 'No campaigns in this queue.',
      children: [
        for (final campaign in records)
          _ApprovalCard(
            title: campaign.title,
            subtitle:
                '${campaign.displayCharityName} · ₹${campaign.goalAmount.toStringAsFixed(0)} goal',
            details: [
              campaign.description.isEmpty
                  ? 'No description'
                  : campaign.description,
              'Collected: ₹${campaign.collectedAmount.toStringAsFixed(0)} · ${campaign.progressPercent}% funded',
            ],
            status: campaign.status,
            icon: Icons.campaign_outlined,
            actions: campaign.status == 'PENDING'
                ? [
                    OutlinedButton(
                      onPressed: actionKey == 'campaign-${campaign.id}'
                          ? null
                          : () => onReject(campaign),
                      child: const Text('Reject'),
                    ),
                    FilledButton(
                      onPressed: actionKey == 'campaign-${campaign.id}'
                          ? null
                          : () => onApprove(campaign),
                      child: const Text('Approve'),
                    ),
                  ]
                : const [],
          ),
      ],
    );
  }
}

class _HelpRequestQueue extends StatelessWidget {
  const _HelpRequestQueue({
    required this.requests,
    required this.actionKey,
    required this.onVerify,
    required this.onReject,
  });

  final List<HelpRequestApprovalRecord> requests;
  final String? actionKey;
  final ValueChanged<HelpRequestApprovalRecord> onVerify;
  final ValueChanged<HelpRequestApprovalRecord> onReject;

  @override
  Widget build(BuildContext context) {
    return _QueuePanel(
      title: 'Help request verification',
      subtitle: '${requests.length} pending request(s)',
      filters: const [],
      selectedFilter: '',
      onFilterChanged: (_) {},
      emptyText: 'No pending help requests.',
      children: [
        for (final request in requests)
          _ApprovalCard(
            title: request.title,
            subtitle: '${request.fullName} · ${request.category}',
            details: [
              'Requested: ₹${request.requiredAmount.toStringAsFixed(0)}',
              'Location: ${[request.city, request.state].whereType<String>().join(', ')}',
              'Supporting documents: ${request.documents}',
            ],
            status: request.verificationStatus,
            icon: request.isUrgent
                ? Icons.priority_high
                : Icons.volunteer_activism_outlined,
            actions: [
              OutlinedButton(
                onPressed: actionKey == 'help-${request.id}'
                    ? null
                    : () => onReject(request),
                child: const Text('Reject'),
              ),
              FilledButton(
                onPressed: actionKey == 'help-${request.id}'
                    ? null
                    : () => onVerify(request),
                child: const Text('Verify'),
              ),
            ],
          ),
      ],
    );
  }
}

class _CampaignReportQueue extends StatelessWidget {
  const _CampaignReportQueue({
    required this.reports,
    required this.status,
    required this.actionKey,
    required this.onStatusChanged,
    required this.onReview,
  });

  final List<CampaignContentReport> reports;
  final String status;
  final String? actionKey;
  final ValueChanged<String> onStatusChanged;
  final void Function(CampaignContentReport, String) onReview;

  @override
  Widget build(BuildContext context) {
    return _QueuePanel(
      title: 'Public campaign reports',
      subtitle: '${reports.length} report(s) in this moderation queue',
      filters: const [
        ('OPEN', 'Open'),
        ('UNDER_REVIEW', 'Under review'),
        ('ACTIONED', 'Actioned'),
        ('DISMISSED', 'Dismissed'),
      ],
      selectedFilter: status,
      onFilterChanged: onStatusChanged,
      emptyText: 'No campaign reports in this queue.',
      children: [
        for (final report in reports)
          _ApprovalCard(
            title: report.campaignTitle,
            subtitle: '${report.charityName} · ${report.reason}',
            details: [
              report.details,
              'Reporter: ${report.reporterEmail ?? 'Anonymous'}',
              if (report.reviewerNote.isNotEmpty)
                'Reviewer note: ${report.reviewerNote}',
            ],
            status: report.status,
            icon: Icons.flag_outlined,
            actions: report.isFinal
                ? const []
                : [
                    if (report.status == 'OPEN')
                      OutlinedButton(
                        onPressed: actionKey == 'campaign-report-${report.id}'
                            ? null
                            : () => onReview(report, 'UNDER_REVIEW'),
                        child: const Text('Start review'),
                      ),
                    OutlinedButton(
                      onPressed: actionKey == 'campaign-report-${report.id}'
                          ? null
                          : () => onReview(report, 'DISMISSED'),
                      child: const Text('Dismiss'),
                    ),
                    FilledButton(
                      onPressed: actionKey == 'campaign-report-${report.id}'
                          ? null
                          : () => onReview(report, 'ACTIONED'),
                      child: const Text('Take down'),
                    ),
                  ],
          ),
      ],
    );
  }
}

class _MediaTakedownQueue extends StatelessWidget {
  const _MediaTakedownQueue({
    required this.requests,
    required this.status,
    required this.actionKey,
    required this.onStatusChanged,
    required this.onReview,
  });

  final List<MediaTakedownRequest> requests;
  final String status;
  final String? actionKey;
  final ValueChanged<String> onStatusChanged;
  final void Function(MediaTakedownRequest, String) onReview;

  @override
  Widget build(BuildContext context) {
    return _QueuePanel(
      title: 'Beneficiary media takedowns',
      subtitle: '${requests.length} request(s) in this privacy queue',
      filters: const [
        ('OPEN', 'Open'),
        ('UNDER_REVIEW', 'Under review'),
        ('REMOVED', 'Removed'),
        ('DISMISSED', 'Dismissed'),
      ],
      selectedFilter: status,
      onFilterChanged: onStatusChanged,
      emptyText: 'No media takedown requests in this queue.',
      children: [
        for (final request in requests)
          _ApprovalCard(
            title: request.campaignTitle,
            subtitle:
                '${request.charityName} · ${request.attachmentType}${request.attachmentCaption.isEmpty ? '' : ' · ${request.attachmentCaption}'}',
            details: [
              request.reason,
              'Requester: ${request.requesterEmail ?? 'Anonymous'}',
              if (request.reviewerNote.isNotEmpty)
                'Reviewer note: ${request.reviewerNote}',
            ],
            status: request.status,
            icon: Icons.photo_library_outlined,
            actions: request.isFinal
                ? const []
                : [
                    if (request.status == 'OPEN')
                      OutlinedButton(
                        onPressed: actionKey == 'media-takedown-${request.id}'
                            ? null
                            : () => onReview(request, 'UNDER_REVIEW'),
                        child: const Text('Start review'),
                      ),
                    OutlinedButton(
                      onPressed: actionKey == 'media-takedown-${request.id}'
                          ? null
                          : () => onReview(request, 'DISMISSED'),
                      child: const Text('Dismiss'),
                    ),
                    FilledButton(
                      onPressed: actionKey == 'media-takedown-${request.id}'
                          ? null
                          : () => onReview(request, 'REMOVED'),
                      child: const Text('Remove media'),
                    ),
                  ],
          ),
      ],
    );
  }
}

class _QueuePanel extends StatelessWidget {
  const _QueuePanel({
    required this.title,
    required this.subtitle,
    required this.filters,
    required this.selectedFilter,
    required this.onFilterChanged,
    required this.emptyText,
    required this.children,
  });

  final String title;
  final String subtitle;
  final List<(String, String)> filters;
  final String selectedFilter;
  final ValueChanged<String> onFilterChanged;
  final String emptyText;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 4),
            Text(subtitle, style: TextStyle(color: Colors.blueGrey.shade700)),
            if (filters.isNotEmpty) ...[
              const SizedBox(height: 14),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final filter in filters)
                    ChoiceChip(
                      label: Text(filter.$2),
                      selected: selectedFilter == filter.$1,
                      onSelected: (_) => onFilterChanged(filter.$1),
                    ),
                ],
              ),
            ],
            const SizedBox(height: 14),
            if (children.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 28),
                child: Center(child: Text(emptyText)),
              )
            else
              ...children.map(
                (child) => Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: child,
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _ApprovalCard extends StatelessWidget {
  const _ApprovalCard({
    required this.title,
    required this.subtitle,
    required this.details,
    required this.status,
    required this.icon,
    required this.actions,
  });

  final String title;
  final String subtitle;
  final List<String> details;
  final String status;
  final IconData icon;
  final List<Widget> actions;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.grey.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.grey.shade200),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              CircleAvatar(child: Icon(icon, size: 20)),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      subtitle,
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                  ],
                ),
              ),
              _StatusPill(status: status),
            ],
          ),
          const SizedBox(height: 12),
          for (final detail in details)
            Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Text(detail, maxLines: 3, overflow: TextOverflow.ellipsis),
            ),
          if (actions.isNotEmpty) ...[
            const SizedBox(height: 10),
            Wrap(
              alignment: WrapAlignment.end,
              spacing: 8,
              runSpacing: 8,
              children: actions,
            ),
          ],
        ],
      ),
    );
  }
}

class _StatusPill extends StatelessWidget {
  const _StatusPill({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      'ACTIVE' || 'APPROVED' || 'VERIFIED' => Colors.green.shade700,
      'REJECTED' => Colors.red.shade700,
      _ => Colors.orange.shade800,
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .12),
        borderRadius: BorderRadius.circular(99),
      ),
      child: Text(
        status,
        style: TextStyle(color: color, fontWeight: FontWeight.w800),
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
        padding: const EdgeInsets.all(16),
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
