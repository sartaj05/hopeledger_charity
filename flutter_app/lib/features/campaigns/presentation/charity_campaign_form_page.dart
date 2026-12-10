import 'dart:async';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/reliability/mobile_reliability.dart';
import '../data/campaign_management_repository.dart';
import '../data/campaign_models.dart';

class CharityCampaignFormPage extends ConsumerStatefulWidget {
  const CharityCampaignFormPage({this.campaignId, super.key});

  final int? campaignId;

  bool get isEditing => campaignId != null;

  @override
  ConsumerState<CharityCampaignFormPage> createState() =>
      _CharityCampaignFormPageState();
}

class _CharityCampaignFormPageState
    extends ConsumerState<CharityCampaignFormPage> {
  final _formKey = GlobalKey<FormState>();
  final _titleController = TextEditingController();
  final _descriptionController = TextEditingController();
  final _goalController = TextEditingController();
  CampaignSummary? _campaign;
  PlatformFile? _selectedImage;
  DateTime? _startDate;
  DateTime? _endDate;
  String? _error;
  bool _draftRestored = false;
  bool _loading = true;
  bool _saving = false;
  Timer? _draftTimer;

  @override
  void initState() {
    super.initState();
    for (final controller in [
      _titleController,
      _descriptionController,
      _goalController,
    ]) {
      controller.addListener(_queueDraftSave);
    }
    if (widget.isEditing) {
      Future<void>.microtask(_loadCampaign);
    } else {
      _loading = false;
      Future<void>.microtask(_restoreDraft);
    }
  }

  @override
  void dispose() {
    _draftTimer?.cancel();
    _titleController.dispose();
    _descriptionController.dispose();
    _goalController.dispose();
    super.dispose();
  }

  void _queueDraftSave() {
    if (widget.isEditing) return;
    _draftTimer?.cancel();
    _draftTimer = Timer(const Duration(milliseconds: 450), () {
      unawaited(_persistDraft());
    });
  }

  Map<String, dynamic> _draftPayload() => {
        'title': _titleController.text,
        'description': _descriptionController.text,
        'goal_amount': _goalController.text,
        'start_date': _startDate?.toIso8601String(),
        'end_date': _endDate?.toIso8601String(),
      };

  Future<void> _persistDraft() async {
    final draft = _draftPayload();
    if (draft.values.every(
      (value) => value == null || '$value'.trim().isEmpty,
    )) {
      return;
    }
    await ref.read(mobileDraftStoreProvider).save('campaign', draft);
  }

  Future<void> _restoreDraft() async {
    final draft = await ref.read(mobileDraftStoreProvider).read('campaign');
    if (!mounted || draft == null) return;
    _titleController.text = '${draft['title'] ?? ''}';
    _descriptionController.text = '${draft['description'] ?? ''}';
    _goalController.text = '${draft['goal_amount'] ?? ''}';
    setState(() {
      _startDate = DateTime.tryParse('${draft['start_date'] ?? ''}');
      _endDate = DateTime.tryParse('${draft['end_date'] ?? ''}');
      _draftRestored = true;
    });
  }

  Future<void> _loadCampaign() async {
    try {
      final campaign = await ref
          .read(campaignManagementRepositoryProvider)
          .loadCampaign(widget.campaignId!);
      if (!mounted) return;
      _titleController.text = campaign.title;
      _descriptionController.text = campaign.description;
      _goalController.text = campaign.goalAmount.toStringAsFixed(2);
      setState(() {
        _campaign = campaign;
        _startDate = campaign.startDate;
        _endDate = campaign.endDate;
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

  Future<void> _pickImage() async {
    final image = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: ['jpg', 'jpeg', 'png', 'webp'],
    );
    if (image == null || !mounted) return;
    setState(() {
      _selectedImage = image;
      _error = null;
    });
  }

  Future<void> _pickDate({required bool start}) async {
    final selected = await showDatePicker(
      context: context,
      initialDate: start
          ? (_startDate ?? DateTime.now())
          : (_endDate ?? _startDate ?? DateTime.now()),
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
      helpText: start
          ? 'Select campaign start date'
          : 'Select campaign end date',
    );
    if (selected == null || !mounted) return;
    setState(() {
      if (start) {
        _startDate = selected;
        if (_endDate != null && _endDate!.isBefore(selected)) {
          _endDate = null;
        }
      } else {
        _endDate = selected;
      }
      _error = null;
    });
    _queueDraftSave();
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    final goal = double.tryParse(_goalController.text.trim());
    if (goal == null || !goal.isFinite || goal <= 0) {
      setState(() => _error = 'Enter a valid goal amount greater than zero.');
      return;
    }
    if (_startDate != null &&
        _endDate != null &&
        _endDate!.isBefore(_startDate!)) {
      setState(() => _error = 'End date must be on or after the start date.');
      return;
    }

    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final repository = ref.read(campaignManagementRepositoryProvider);
      if (widget.isEditing) {
        await repository.updateCampaign(
          campaignId: widget.campaignId!,
          title: _titleController.text,
          description: _descriptionController.text,
          goalAmount: goal,
          startDate: _startDate,
          endDate: _endDate,
          image: _selectedImage,
        );
      } else {
        await repository.createCampaign(
          title: _titleController.text,
          description: _descriptionController.text,
          goalAmount: goal,
          startDate: _startDate,
          endDate: _endDate,
          image: _selectedImage,
        );
      }
      await ref.read(mobileDraftStoreProvider).clear('campaign');
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            widget.isEditing
                ? 'Campaign resubmitted for review.'
                : 'Campaign created and submitted for review.',
          ),
        ),
      );
      Navigator.of(context).pop(true);
    } on CampaignManagementFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return Scaffold(
        appBar: AppBar(
          title: Text(widget.isEditing ? 'Edit campaign' : 'New campaign'),
        ),
        body: const Center(child: CircularProgressIndicator()),
      );
    }

    final cannotEdit = _campaign != null && !_campaign!.canEdit;
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.isEditing ? 'Edit campaign' : 'New campaign'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (_error != null) ...[
                      _MessageBanner(message: _error!),
                      const SizedBox(height: 14),
                    ],
                    if (_draftRestored) ...[
                      const _DraftBanner(),
                      const SizedBox(height: 14),
                    ],
                    if (cannotEdit)
                      Card(
                        color: Theme.of(context).colorScheme.secondaryContainer,
                        child: const Padding(
                          padding: EdgeInsets.all(16),
                          child: Text(
                            'This campaign is already under review or approved and cannot be edited right now.',
                          ),
                        ),
                      ),
                    if (cannotEdit) const SizedBox(height: 14),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(22),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Text(
                              'Campaign details',
                              style: Theme.of(context).textTheme.titleLarge
                                  ?.copyWith(fontWeight: FontWeight.w800),
                            ),
                            const SizedBox(height: 16),
                            TextFormField(
                              controller: _titleController,
                              enabled: !cannotEdit && !_saving,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                labelText: 'Campaign title',
                                prefixIcon: Icon(Icons.title),
                              ),
                              validator: (value) =>
                                  value == null || value.trim().length < 5
                                  ? 'Enter a title with at least 5 characters.'
                                  : null,
                            ),
                            const SizedBox(height: 14),
                            TextFormField(
                              controller: _descriptionController,
                              enabled: !cannotEdit && !_saving,
                              minLines: 4,
                              maxLines: 7,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                labelText: 'Description',
                                alignLabelWithHint: true,
                                prefixIcon: Icon(Icons.notes_outlined),
                              ),
                              validator: (value) =>
                                  value == null || value.trim().length < 20
                                  ? 'Add at least 20 characters describing the campaign.'
                                  : null,
                            ),
                            const SizedBox(height: 14),
                            TextFormField(
                              controller: _goalController,
                              enabled: !cannotEdit && !_saving,
                              keyboardType:
                                  const TextInputType.numberWithOptions(
                                    decimal: true,
                                  ),
                              decoration: const InputDecoration(
                                labelText: 'Funding goal',
                                prefixText: '₹ ',
                                prefixIcon: Icon(Icons.payments_outlined),
                              ),
                              validator: (value) {
                                final amount = double.tryParse(
                                  value?.trim() ?? '',
                                );
                                if (amount == null ||
                                    !amount.isFinite ||
                                    amount <= 0) {
                                  return 'Enter a valid goal greater than zero.';
                                }
                                if (_campaign != null &&
                                    amount < _campaign!.collectedAmount) {
                                  return 'Goal cannot be lower than the amount already collected.';
                                }
                                return null;
                              },
                            ),
                            const SizedBox(height: 20),
                            Text(
                              'Schedule (optional)',
                              style: Theme.of(context).textTheme.titleMedium
                                  ?.copyWith(fontWeight: FontWeight.w800),
                            ),
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Expanded(
                                  child: _DateButton(
                                    label: 'Start date',
                                    date: _startDate,
                                    enabled: !cannotEdit && !_saving,
                                    onPressed: () => _pickDate(start: true),
                                  ),
                                ),
                                const SizedBox(width: 12),
                                Expanded(
                                  child: _DateButton(
                                    label: 'End date',
                                    date: _endDate,
                                    enabled: !cannotEdit && !_saving,
                                    onPressed: () => _pickDate(start: false),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 20),
                            Text(
                              'Campaign image (optional)',
                              style: Theme.of(context).textTheme.titleMedium
                                  ?.copyWith(fontWeight: FontWeight.w800),
                            ),
                            const SizedBox(height: 8),
                            Text(
                              'JPG, PNG, or WebP up to 5 MB. A new image replaces the current image.',
                              style: TextStyle(color: Colors.blueGrey.shade700),
                            ),
                            const SizedBox(height: 12),
                            OutlinedButton.icon(
                              onPressed: cannotEdit || _saving
                                  ? null
                                  : _pickImage,
                              icon: const Icon(Icons.image_outlined),
                              label: Text(
                                _selectedImage?.name ?? 'Choose image',
                              ),
                            ),
                            const SizedBox(height: 22),
                            FilledButton.icon(
                              onPressed: cannotEdit || _saving ? null : _save,
                              icon: _saving
                                  ? const SizedBox(
                                      width: 18,
                                      height: 18,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    )
                                  : const Icon(Icons.send_outlined),
                              label: Text(
                                _saving ? 'Submitting...' : 'Submit for review',
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 14),
                    Text(
                      'Your campaign stays private until the charity review team approves it.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _DateButton extends StatelessWidget {
  const _DateButton({
    required this.label,
    required this.date,
    required this.enabled,
    required this.onPressed,
  });

  final String label;
  final DateTime? date;
  final bool enabled;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return OutlinedButton(
      onPressed: enabled ? onPressed : null,
      style: OutlinedButton.styleFrom(
        alignment: Alignment.centerLeft,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.labelMedium),
          const SizedBox(height: 4),
          Text(date == null ? 'Not set' : _formatDate(date!)),
        ],
      ),
    );
  }
}

class _DraftBanner extends StatelessWidget {
  const _DraftBanner();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.blue.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.blue.shade200),
      ),
      child: const Text(
        'Your saved campaign draft was restored. It remains on this device until submission.',
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message});

  final String message;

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
          ],
        ),
      ),
    );
  }
}

String _formatDate(DateTime value) =>
    '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';
