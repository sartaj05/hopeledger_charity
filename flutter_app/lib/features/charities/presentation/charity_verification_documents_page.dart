import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../data/charity_models.dart';
import '../data/charity_verification_repository.dart';

class CharityVerificationDocumentsPage extends ConsumerStatefulWidget {
  const CharityVerificationDocumentsPage({super.key});

  @override
  ConsumerState<CharityVerificationDocumentsPage> createState() =>
      _CharityVerificationDocumentsPageState();
}

class _CharityVerificationDocumentsPageState
    extends ConsumerState<CharityVerificationDocumentsPage> {
  final _titleController = TextEditingController();
  List<CharityVerificationDocument> _documents = const [];
  PlatformFile? _selectedFile;
  String _documentType = 'REGISTRATION_CERTIFICATE';
  String? _error;
  String? _success;
  int? _downloadingId;
  bool _loading = true;
  bool _uploading = false;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadDocuments);
  }

  @override
  void dispose() {
    _titleController.dispose();
    super.dispose();
  }

  Future<void> _loadDocuments() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final documents = await ref
          .read(charityVerificationRepositoryProvider)
          .loadDocuments();
      if (!mounted) return;
      setState(() {
        _documents = documents;
        _loading = false;
      });
    } on CharityVerificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _pickFile() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png', 'webp'],
    );
    if (file == null || !mounted) return;
    setState(() {
      _selectedFile = file;
      _error = null;
      _success = null;
    });
  }

  Future<void> _upload() async {
    final file = _selectedFile;
    final title = _titleController.text.trim();
    if (file == null) {
      setState(() => _error = 'Select a PDF or image document first.');
      return;
    }
    if (title.isEmpty) {
      setState(() => _error = 'Enter a document title.');
      return;
    }

    setState(() {
      _uploading = true;
      _error = null;
      _success = null;
    });
    try {
      await ref
          .read(charityVerificationRepositoryProvider)
          .uploadDocument(
            documentType: _documentType,
            title: title,
            file: file,
          );
      if (!mounted) return;
      _titleController.clear();
      setState(() {
        _selectedFile = null;
        _uploading = false;
        _success = 'Verification document uploaded for review.';
      });
      await _loadDocuments();
    } on CharityVerificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _uploading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _download(CharityVerificationDocument document) async {
    setState(() {
      _downloadingId = document.id;
      _error = null;
      _success = null;
    });
    try {
      await ref
          .read(charityVerificationRepositoryProvider)
          .downloadDocument(document);
      if (!mounted) return;
      setState(() {
        _downloadingId = null;
        _success = 'Document saved successfully.';
      });
    } on CharityVerificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _downloadingId = null;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Verification documents'),
        actions: [
          IconButton(
            tooltip: 'Refresh documents',
            onPressed: _loading ? null : _loadDocuments,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && _documents.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 820),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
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
                                    'Upload private proof for charity verification. Documents are only accessible to your charity and authorized reviewers.',
                                    style: TextStyle(
                                      color: Theme.of(
                                        context,
                                      ).colorScheme.onPrimaryContainer,
                                      height: 1.45,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                        if (_error != null) ...[
                          const SizedBox(height: 14),
                          _MessageBanner(message: _error!, isError: true),
                        ],
                        if (_success != null) ...[
                          const SizedBox(height: 14),
                          _MessageBanner(message: _success!, isError: false),
                        ],
                        const SizedBox(height: 18),
                        _UploadCard(
                          titleController: _titleController,
                          documentType: _documentType,
                          selectedFile: _selectedFile,
                          uploading: _uploading,
                          onTypeChanged: (value) {
                            if (value != null) {
                              setState(() => _documentType = value);
                            }
                          },
                          onPickFile: _pickFile,
                          onUpload: _upload,
                        ),
                        const SizedBox(height: 18),
                        _DocumentsCard(
                          documents: _documents,
                          downloadingId: _downloadingId,
                          onDownload: _download,
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
    );
  }
}

class _UploadCard extends StatelessWidget {
  const _UploadCard({
    required this.titleController,
    required this.documentType,
    required this.selectedFile,
    required this.uploading,
    required this.onTypeChanged,
    required this.onPickFile,
    required this.onUpload,
  });

  final TextEditingController titleController;
  final String documentType;
  final PlatformFile? selectedFile;
  final bool uploading;
  final ValueChanged<String?> onTypeChanged;
  final VoidCallback onPickFile;
  final VoidCallback onUpload;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Upload a verification document',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 14),
            DropdownButtonFormField<String>(
              initialValue: documentType,
              decoration: const InputDecoration(
                labelText: 'Document type',
                prefixIcon: Icon(Icons.category_outlined),
              ),
              items: const [
                DropdownMenuItem(
                  value: 'REGISTRATION_CERTIFICATE',
                  child: Text('Registration certificate'),
                ),
                DropdownMenuItem(value: 'PAN_CARD', child: Text('PAN card')),
                DropdownMenuItem(
                  value: 'NGO_DARPAN',
                  child: Text('NGO Darpan'),
                ),
                DropdownMenuItem(
                  value: 'TAX_APPROVAL',
                  child: Text('Tax approval'),
                ),
                DropdownMenuItem(
                  value: 'BANK_PROOF',
                  child: Text('Bank proof'),
                ),
                DropdownMenuItem(value: 'OTHER', child: Text('Other')),
              ],
              onChanged: uploading ? null : onTypeChanged,
            ),
            const SizedBox(height: 14),
            TextField(
              controller: titleController,
              enabled: !uploading,
              decoration: const InputDecoration(
                labelText: 'Document title',
                prefixIcon: Icon(Icons.title_outlined),
              ),
            ),
            const SizedBox(height: 14),
            OutlinedButton.icon(
              onPressed: uploading ? null : onPickFile,
              icon: const Icon(Icons.attach_file),
              label: Text(
                selectedFile == null
                    ? 'Choose PDF or image'
                    : selectedFile!.name,
                overflow: TextOverflow.ellipsis,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              'Allowed: PDF, JPG, JPEG, PNG, or WEBP. Maximum size: 10 MB.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: uploading ? null : onUpload,
              icon: uploading
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.cloud_upload_outlined),
              label: Text(uploading ? 'Uploading...' : 'Upload for review'),
            ),
          ],
        ),
      ),
    );
  }
}

class _DocumentsCard extends StatelessWidget {
  const _DocumentsCard({
    required this.documents,
    required this.downloadingId,
    required this.onDownload,
  });

  final List<CharityVerificationDocument> documents;
  final int? downloadingId;
  final ValueChanged<CharityVerificationDocument> onDownload;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Submitted documents',
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                ),
                Text('${documents.length}'),
              ],
            ),
            const SizedBox(height: 14),
            if (documents.isEmpty)
              const Padding(
                padding: EdgeInsets.all(22),
                child: Text(
                  'No verification documents uploaded yet.',
                  textAlign: TextAlign.center,
                ),
              )
            else
              for (final document in documents)
                _DocumentTile(
                  document: document,
                  downloading: downloadingId == document.id,
                  onDownload: () => onDownload(document),
                ),
          ],
        ),
      ),
    );
  }
}

class _DocumentTile extends StatelessWidget {
  const _DocumentTile({
    required this.document,
    required this.downloading,
    required this.onDownload,
  });

  final CharityVerificationDocument document;
  final bool downloading;
  final VoidCallback onDownload;

  @override
  Widget build(BuildContext context) {
    final status = document.reviewStatus;
    final isVerified = status == 'VERIFIED';
    final isRejected = status == 'REJECTED';
    final color = isVerified
        ? Colors.green
        : isRejected
        ? Colors.red
        : Colors.orange;
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.pageBackground,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Icon(Icons.description_outlined, color: AppTheme.primary),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      document.title,
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      document.documentTypeLabel,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(99),
                ),
                child: Text(
                  status,
                  style: TextStyle(
                    color: color.shade700,
                    fontSize: 12,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ],
          ),
          if (document.rejectionReason?.isNotEmpty == true) ...[
            const SizedBox(height: 9),
            Text(
              'Reviewer note: ${document.rejectionReason}',
              style: TextStyle(color: color.shade700, height: 1.35),
            ),
          ],
          const SizedBox(height: 10),
          Align(
            alignment: Alignment.centerLeft,
            child: OutlinedButton.icon(
              onPressed: downloading ? null : onDownload,
              icon: downloading
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.download_outlined),
              label: Text(downloading ? 'Preparing...' : 'Save document'),
            ),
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
