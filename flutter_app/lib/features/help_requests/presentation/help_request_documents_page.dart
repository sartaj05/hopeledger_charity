import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../data/help_request_repository.dart';

class HelpRequestDocumentsPage extends ConsumerStatefulWidget {
  const HelpRequestDocumentsPage({required this.requestId, super.key});

  final int requestId;

  @override
  ConsumerState<HelpRequestDocumentsPage> createState() =>
      _HelpRequestDocumentsPageState();
}

class _HelpRequestDocumentsPageState
    extends ConsumerState<HelpRequestDocumentsPage> {
  final _titleController = TextEditingController();
  List<HelpRequestDocumentSummary> _documents = const [];
  PlatformFile? _selectedFile;
  String _documentType = 'OTHER';
  bool _loading = true;
  bool _uploading = false;
  int? _downloadingId;
  String? _error;
  String? _success;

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
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final requests = await ref
          .read(helpRequestRepositoryProvider)
          .loadMyRequests();
      final request = requests.firstWhere(
        (item) => item.id == widget.requestId,
        orElse: () => throw const HelpRequestFailure('Help request not found.'),
      );
      if (!mounted) return;
      setState(() {
        _documents = request.documents;
        _loading = false;
      });
    } on HelpRequestFailure catch (error) {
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
      allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png'],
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
      setState(() => _error = 'Select a PDF, JPG, JPEG, or PNG file.');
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
          .read(helpRequestRepositoryProvider)
          .uploadDocument(
            requestId: widget.requestId,
            documentType: _documentType,
            title: title,
            file: file,
          );
      if (!mounted) return;
      _titleController.clear();
      setState(() {
        _selectedFile = null;
        _uploading = false;
        _success = 'Document uploaded successfully.';
      });
      await _loadDocuments();
    } on HelpRequestFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _uploading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _download(HelpRequestDocumentSummary document) async {
    setState(() {
      _downloadingId = document.id;
      _error = null;
      _success = null;
    });

    try {
      final location = await ref
          .read(helpRequestRepositoryProvider)
          .downloadDocument(requestId: widget.requestId, document: document);
      if (!mounted) return;
      setState(() {
        _downloadingId = null;
        _success = 'Document saved successfully.';
      });
      if (location.isEmpty) return;
    } on HelpRequestFailure catch (error) {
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
      appBar: AppBar(title: Text('Documents · #${widget.requestId}')),
      body: _loading && _documents.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 760),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          'Supporting documents',
                          style: Theme.of(context).textTheme.headlineMedium
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Upload proof for this help request. Files are checked by the Django API and reviewed before approval.',
                          style: Theme.of(context).textTheme.bodyLarge
                              ?.copyWith(
                                color: Colors.blueGrey.shade700,
                                height: 1.5,
                              ),
                        ),
                        const SizedBox(height: 20),
                        if (_error != null)
                          _MessageBanner(text: _error!, error: true),
                        if (_success != null) ...[
                          if (_error != null) const SizedBox(height: 10),
                          _MessageBanner(text: _success!, error: false),
                        ],
                        if (_error != null || _success != null)
                          const SizedBox(height: 20),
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
                        const SizedBox(height: 20),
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
              'Upload a document',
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
                DropdownMenuItem(value: 'ID_PROOF', child: Text('ID proof')),
                DropdownMenuItem(
                  value: 'MEDICAL_BILL',
                  child: Text('Medical bill'),
                ),
                DropdownMenuItem(
                  value: 'EDUCATION_PROOF',
                  child: Text('Education proof'),
                ),
                DropdownMenuItem(
                  value: 'INCOME_PROOF',
                  child: Text('Income proof'),
                ),
                DropdownMenuItem(value: 'OTHER', child: Text('Other')),
              ],
              onChanged: onTypeChanged,
            ),
            const SizedBox(height: 14),
            TextField(
              controller: titleController,
              decoration: const InputDecoration(
                labelText: 'Document title',
                hintText: 'Example: Hospital bill',
                prefixIcon: Icon(Icons.title),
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
              'Allowed: PDF, JPG, JPEG, PNG · Maximum 5 MB',
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: Colors.blueGrey.shade600),
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: uploading ? null : onUpload,
              icon: uploading
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.upload_file),
              label: Text(uploading ? 'Uploading...' : 'Upload document'),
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

  final List<HelpRequestDocumentSummary> documents;
  final int? downloadingId;
  final ValueChanged<HelpRequestDocumentSummary> onDownload;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: documents.isEmpty
            ? const Padding(
                padding: EdgeInsets.all(22),
                child: Column(
                  children: [
                    Icon(Icons.folder_open_outlined, size: 46),
                    SizedBox(height: 10),
                    Text(
                      'No documents uploaded yet.',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
              )
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Uploaded documents',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 12),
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

  final HelpRequestDocumentSummary document;
  final bool downloading;
  final VoidCallback onDownload;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppTheme.pageBackground,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        children: [
          const Icon(Icons.description_outlined, color: AppTheme.primary),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  document.title,
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 4),
                Text(
                  '${document.documentType} · ${document.isVerified ? 'Verified' : 'Awaiting review'}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: document.isVerified
                        ? Colors.teal.shade700
                        : Colors.amber.shade800,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ],
            ),
          ),
          IconButton(
            tooltip: 'Download document',
            onPressed: downloading ? null : onDownload,
            icon: downloading
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.download_outlined),
          ),
        ],
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.text, required this.error});

  final String text;
  final bool error;

  @override
  Widget build(BuildContext context) {
    final color = error ? Colors.red : Colors.teal;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: color.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.shade200),
      ),
      child: Text(
        text,
        style: TextStyle(color: color.shade800, fontWeight: FontWeight.w600),
      ),
    );
  }
}
