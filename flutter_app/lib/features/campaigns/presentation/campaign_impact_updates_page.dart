import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/campaign_management_repository.dart';
import '../data/campaign_models.dart';

class CampaignImpactUpdatesPage extends ConsumerStatefulWidget {
  const CampaignImpactUpdatesPage({required this.campaignId, super.key});

  final int campaignId;

  @override
  ConsumerState<CampaignImpactUpdatesPage> createState() =>
      _CampaignImpactUpdatesPageState();
}

class _CampaignImpactUpdatesPageState
    extends ConsumerState<CampaignImpactUpdatesPage> {
  final _titleController = TextEditingController();
  final _descriptionController = TextEditingController();
  final _milestoneController = TextEditingController();
  final _percentController = TextEditingController(text: '0');
  final _amountController = TextEditingController();
  final _captionController = TextEditingController();
  final _consentReferenceController = TextEditingController();
  List<CampaignImpactUpdate> _updates = const [];
  PlatformFile? _attachment;
  String _attachmentType = 'PHOTO';
  String _attachmentConsentStatus = 'PENDING';
  bool _attachmentIsPublic = false;
  String? _error;
  bool _loading = true;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadUpdates);
  }

  @override
  void dispose() {
    _titleController.dispose();
    _descriptionController.dispose();
    _milestoneController.dispose();
    _percentController.dispose();
    _amountController.dispose();
    _captionController.dispose();
    _consentReferenceController.dispose();
    super.dispose();
  }

  Future<void> _loadUpdates() async {
    if (mounted) setState(() => _loading = true);
    try {
      final updates = await ref
          .read(campaignManagementRepositoryProvider)
          .loadImpactUpdates(widget.campaignId);
      if (!mounted) return;
      setState(() {
        _updates = updates;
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

  Future<void> _pickAttachment() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: _attachmentType == 'PHOTO'
          ? ['jpg', 'jpeg', 'png', 'webp']
          : ['pdf', 'jpg', 'jpeg', 'png', 'webp'],
    );
    if (!mounted || file == null) return;
    setState(() => _attachment = file);
  }

  Future<void> _save() async {
    final title = _titleController.text.trim();
    final description = _descriptionController.text.trim();
    final percent = int.tryParse(_percentController.text.trim());
    final amount = double.tryParse(_amountController.text.trim());
    if (title.isEmpty || description.isEmpty) {
      setState(() => _error = 'Add a title and a description for this update.');
      return;
    }
    if (percent == null || percent < 0 || percent > 100) {
      setState(() => _error = 'Milestone progress must be between 0 and 100.');
      return;
    }
    if (_amountController.text.trim().isNotEmpty && amount == null) {
      setState(() => _error = 'Enter a valid amount spent.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await ref
          .read(campaignManagementRepositoryProvider)
          .createImpactUpdate(
            campaignId: widget.campaignId,
            title: title,
            description: description,
            milestoneLabel: _milestoneController.text,
            milestonePercent: percent,
            amountSpent: amount,
            attachment: _attachment,
            attachmentType: _attachmentType,
            attachmentCaption: _captionController.text,
            attachmentIsPublic: _attachmentIsPublic,
            attachmentConsentStatus: _attachmentConsentStatus,
            attachmentConsentReference: _consentReferenceController.text,
          );
      _titleController.clear();
      _descriptionController.clear();
      _milestoneController.clear();
      _percentController.text = '0';
      _amountController.clear();
      _captionController.clear();
      _consentReferenceController.clear();
      setState(() => _attachment = null);
      await _loadUpdates();
    } on CampaignManagementFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Campaign impact updates')),
      body: RefreshIndicator(
        onRefresh: _loadUpdates,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 40),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 900),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Show donors what their support made possible.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Publish milestones, photos, and expense proofs from the campaign workspace.',
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                    const SizedBox(height: 20),
                    _buildComposer(context),
                    const SizedBox(height: 24),
                    if (_loading && _updates.isEmpty)
                      const Center(child: CircularProgressIndicator())
                    else if (_error != null && _updates.isEmpty)
                      _MessageCard(message: _error!, onRetry: _loadUpdates)
                    else if (_updates.isEmpty)
                      const _MessageCard(
                        message: 'No impact updates have been published yet.',
                      )
                    else
                      ..._updates.map(
                        (update) => _ImpactUpdateCard(update: update),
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

  Widget _buildComposer(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Add an update',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _titleController,
              decoration: const InputDecoration(labelText: 'Update title'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _descriptionController,
              minLines: 3,
              maxLines: 6,
              decoration: const InputDecoration(labelText: 'What changed?'),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _milestoneController,
                    decoration: const InputDecoration(labelText: 'Milestone'),
                  ),
                ),
                const SizedBox(width: 12),
                SizedBox(
                  width: 120,
                  child: TextField(
                    controller: _percentController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'Progress %'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _amountController,
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              decoration: const InputDecoration(
                labelText: 'Amount spent (optional)',
                prefixText: '₹ ',
              ),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _attachmentType,
              decoration: const InputDecoration(labelText: 'Attachment type'),
              items: const [
                DropdownMenuItem(value: 'PHOTO', child: Text('Photo')),
                DropdownMenuItem(
                  value: 'EXPENSE_PROOF',
                  child: Text('Expense proof'),
                ),
              ],
              onChanged: (value) {
                if (value == null) return;
                setState(() {
                  _attachmentType = value;
                  _attachmentConsentStatus = value == 'PHOTO'
                      ? 'PENDING'
                      : 'NOT_REQUIRED';
                  _attachmentIsPublic = false;
                  _attachment = null;
                  _consentReferenceController.clear();
                });
              },
            ),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: _pickAttachment,
              icon: const Icon(Icons.attach_file),
              label: Text(_attachment?.name ?? 'Choose photo or proof'),
            ),
            if (_attachment != null) ...[
              const SizedBox(height: 8),
              TextField(
                controller: _captionController,
                decoration: const InputDecoration(
                  labelText: 'Attachment caption',
                ),
              ),
              if (_attachmentType == 'PHOTO') ...[
                DropdownButtonFormField<String>(
                  initialValue: _attachmentConsentStatus,
                  decoration: const InputDecoration(
                    labelText: 'Beneficiary media consent',
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'PENDING',
                      child: Text('Consent pending · keep private'),
                    ),
                    DropdownMenuItem(
                      value: 'CONFIRMED',
                      child: Text('Consent confirmed · publish photo'),
                    ),
                  ],
                  onChanged: (value) {
                    if (value == null) return;
                    setState(() {
                      _attachmentConsentStatus = value;
                      _attachmentIsPublic = value == 'CONFIRMED';
                    });
                  },
                ),
                if (_attachmentConsentStatus == 'CONFIRMED') ...[
                  const SizedBox(height: 10),
                  TextField(
                    controller: _consentReferenceController,
                    decoration: const InputDecoration(
                      labelText: 'Consent reference or record',
                      hintText:
                          'For example: signed form or internal reference',
                    ),
                  ),
                ],
              ] else
                Text(
                  'Expense proofs remain private and do not require beneficiary media consent.',
                  style: TextStyle(color: Colors.blueGrey.shade700),
                ),
            ],
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(_error!, style: TextStyle(color: Colors.red.shade700)),
            ],
            const SizedBox(height: 12),
            Align(
              alignment: Alignment.centerRight,
              child: FilledButton.icon(
                onPressed: _saving ? null : _save,
                icon: _saving
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.publish_outlined),
                label: const Text('Publish update'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ImpactUpdateCard extends StatelessWidget {
  const _ImpactUpdateCard({required this.update});

  final CampaignImpactUpdate update;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              update.title,
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            Text(update.description),
            if (update.milestoneLabel.isNotEmpty) ...[
              const SizedBox(height: 12),
              Text(
                '${update.milestoneLabel} · ${update.milestonePercent}%',
                style: TextStyle(
                  color: Theme.of(context).colorScheme.primary,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
            if (update.amountSpent != null) ...[
              const SizedBox(height: 6),
              Text('₹${update.amountSpent!.toStringAsFixed(2)} reported spent'),
            ],
            if (update.attachments.isNotEmpty) ...[
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: update.attachments
                    .map(
                      (attachment) => Chip(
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
                    )
                    .toList(),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard({required this.message, this.onRetry});

  final String message;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            Text(message, textAlign: TextAlign.center),
            if (onRetry != null) ...[
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh),
                label: const Text('Try again'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
