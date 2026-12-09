import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../data/charity_models.dart';
import '../data/charity_repository.dart';

class SavedCharitiesPage extends ConsumerStatefulWidget {
  const SavedCharitiesPage({super.key});

  @override
  ConsumerState<SavedCharitiesPage> createState() => _SavedCharitiesPageState();
}

class _SavedCharitiesPageState extends ConsumerState<SavedCharitiesPage> {
  List<SavedCharity> _saved = const [];
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadSaved();
  }

  Future<void> _loadSaved({bool showLoading = true}) async {
    if (showLoading && mounted) setState(() => _loading = true);
    try {
      final saved = await ref
          .read(charityRepositoryProvider)
          .loadSavedCharities();
      if (!mounted) return;
      setState(() {
        _saved = saved;
        _error = null;
        _loading = false;
      });
    } on CharityFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    }
  }

  Future<void> _toggleFavorite(SavedCharity saved) async {
    try {
      final updated = await ref
          .read(charityRepositoryProvider)
          .setFavorite(saved.charity.id, isFavorite: !saved.isFavorite);
      if (!mounted) return;
      setState(() {
        _saved = [
          for (final item in _saved)
            item.charity.id == saved.charity.id ? updated : item,
        ];
      });
    } on CharityFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
  }

  Future<void> _remove(SavedCharity saved) async {
    try {
      await ref.read(charityRepositoryProvider).unsaveCharity(saved.charity.id);
      if (!mounted) return;
      setState(() {
        _saved = _saved
            .where((item) => item.charity.id != saved.charity.id)
            .toList();
      });
    } on CharityFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Saved charities'),
        actions: [
          IconButton(
            tooltip: 'Refresh saved charities',
            onPressed: _loading ? null : () => _loadSaved(showLoading: false),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _loadSaved(showLoading: false),
        child: _loading && _saved.isEmpty
            ? const Center(child: CircularProgressIndicator())
            : _error != null && _saved.isEmpty
            ? _SavedError(message: _error!, onRetry: _loadSaved)
            : ListView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 900),
                      child: _saved.isEmpty
                          ? const _SavedEmpty()
                          : Column(
                              children: [
                                for (final saved in _saved)
                                  _SavedCharityTile(
                                    saved: saved,
                                    onOpen: () => context.push(
                                      '/charities/${saved.charity.id}',
                                    ),
                                    onToggleFavorite: () =>
                                        _toggleFavorite(saved),
                                    onRemove: () => _remove(saved),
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

class _SavedCharityTile extends StatelessWidget {
  const _SavedCharityTile({
    required this.saved,
    required this.onOpen,
    required this.onToggleFavorite,
    required this.onRemove,
  });

  final SavedCharity saved;
  final VoidCallback onOpen;
  final VoidCallback onToggleFavorite;
  final VoidCallback onRemove;

  @override
  Widget build(BuildContext context) {
    final charity = saved.charity;
    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      child: ListTile(
        onTap: onOpen,
        contentPadding: const EdgeInsets.fromLTRB(18, 10, 10, 10),
        leading: CircleAvatar(child: Text(charity.initials)),
        title: Text(
          charity.organizationName,
          style: const TextStyle(fontWeight: FontWeight.w800),
        ),
        subtitle: Text(
          '${charity.locationLabel}\n${charity.mission.isEmpty ? 'No public mission added yet.' : charity.mission}',
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
        ),
        isThreeLine: true,
        trailing: Wrap(
          spacing: 0,
          children: [
            IconButton(
              tooltip: saved.isFavorite
                  ? 'Remove favorite'
                  : 'Mark as favorite',
              onPressed: onToggleFavorite,
              icon: Icon(
                saved.isFavorite ? Icons.star : Icons.star_border,
                color: saved.isFavorite ? Colors.amber.shade700 : null,
              ),
            ),
            IconButton(
              tooltip: 'Remove saved charity',
              onPressed: onRemove,
              icon: const Icon(Icons.delete_outline),
            ),
          ],
        ),
      ),
    );
  }
}

class _SavedEmpty extends StatelessWidget {
  const _SavedEmpty();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          children: [
            Icon(
              Icons.bookmark_border,
              size: 46,
              color: Colors.blueGrey.shade400,
            ),
            const SizedBox(height: 12),
            Text(
              'No saved charities yet.',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            const Text('Save approved charities from the public directory.'),
          ],
        ),
      ),
    );
  }
}

class _SavedError extends StatelessWidget {
  const _SavedError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(28),
      children: [
        Text(message, textAlign: TextAlign.center),
        const SizedBox(height: 14),
        Center(
          child: OutlinedButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh),
            label: const Text('Try again'),
          ),
        ),
      ],
    );
  }
}
