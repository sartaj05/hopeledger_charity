import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../auth/application/auth_controller.dart';
import '../../../core/localization/app_localizations.dart';
import '../data/charity_models.dart';
import '../data/charity_repository.dart';

class CharitiesPage extends ConsumerStatefulWidget {
  const CharitiesPage({super.key});

  @override
  ConsumerState<CharitiesPage> createState() => _CharitiesPageState();
}

class _CharitiesPageState extends ConsumerState<CharitiesPage> {
  final _searchController = TextEditingController();
  List<CharitySummary> _charities = const [];
  String? _error;
  bool _loading = true;
  String _state = '';
  String _ordering = 'newest';
  bool _hasNext = false;
  bool _hasPrevious = false;
  int _page = 1;

  @override
  void initState() {
    super.initState();
    _loadCharities();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadCharities({bool showLoading = true, int? page}) async {
    if (showLoading && mounted) setState(() => _loading = true);

    try {
      final requestedPage = page ?? _page;
      final data = await ref
          .read(charityRepositoryProvider)
          .loadCharityPage(
            page: requestedPage,
            search: _searchController.text,
            state: _state,
            ordering: _ordering,
          );
      if (!mounted) return;
      setState(() {
        _charities = data.charities;
        _page = requestedPage;
        _hasNext = data.hasNext;
        _hasPrevious = data.hasPrevious;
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

  Future<void> _applyFilters() async {
    if (mounted) setState(() => _page = 1);
    await _loadCharities(page: 1);
  }

  List<String> get _locations {
    final values =
        _charities
            .map((charity) => charity.state.trim())
            .where((value) => value.isNotEmpty)
            .toSet()
            .toList()
          ..sort();
    return ['', ...values];
  }

  @override
  Widget build(BuildContext context) {
    final filtered = _charities;
    final l10n = context.l10n;
    final canSave =
        ref.watch(authControllerProvider).user?.isNormalUser == true;

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('explore_charities')),
        actions: [
          IconButton(
            tooltip: l10n.t('refresh_charities'),
            onPressed: _loading
                ? null
                : () => _loadCharities(showLoading: false),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _loadCharities(showLoading: false),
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
                      'Find organisations making a verified difference.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Browse approved charities before choosing where your support should go.',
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
                        labelText: l10n.t('search_charities'),
                        hintText: 'Name, mission, city, or registration number',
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
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: _locations
                            .map(
                              (location) => Padding(
                                padding: const EdgeInsets.only(right: 8),
                                child: ChoiceChip(
                                  label: Text(
                                    location.isEmpty
                                        ? l10n.t('all_states')
                                        : location,
                                  ),
                                  selected: _state == location,
                                  onSelected: (_) {
                                    setState(() => _state = location);
                                    _applyFilters();
                                  },
                                ),
                              ),
                            )
                            .toList(),
                      ),
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      initialValue: _ordering,
                      decoration: InputDecoration(
                        labelText: l10n.t('sort_charities'),
                      ),
                      items: [
                        DropdownMenuItem(
                          value: 'newest',
                          child: Text(l10n.t('newest')),
                        ),
                        DropdownMenuItem(
                          value: 'name',
                          child: Text(l10n.t('name_a_to_z')),
                        ),
                        DropdownMenuItem(
                          value: 'received',
                          child: Text(l10n.t('most_received')),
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
                    const SizedBox(height: 22),
                    if (_loading && _charities.isEmpty)
                      const _LoadingState()
                    else if (_error != null && _charities.isEmpty)
                      _ErrorState(
                        message: _error!,
                        onRetry: () => _loadCharities(),
                      )
                    else if (filtered.isEmpty)
                      const _EmptyState()
                    else
                      LayoutBuilder(
                        builder: (context, constraints) {
                          final columns = constraints.maxWidth >= 760 ? 2 : 1;
                          return GridView.builder(
                            shrinkWrap: true,
                            physics: const NeverScrollableScrollPhysics(),
                            itemCount: filtered.length,
                            gridDelegate:
                                SliverGridDelegateWithFixedCrossAxisCount(
                                  crossAxisCount: columns,
                                  crossAxisSpacing: 16,
                                  mainAxisSpacing: 16,
                                  mainAxisExtent: 264,
                                ),
                            itemBuilder: (context, index) => _CharityCard(
                              charity: filtered[index],
                              canSave: canSave,
                            ),
                          );
                        },
                      ),
                    if (filtered.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      _CharityPagination(
                        page: _page,
                        hasNext: _hasNext,
                        hasPrevious: _hasPrevious,
                        loading: _loading,
                        onPrevious: () => _loadCharities(page: _page - 1),
                        onNext: () => _loadCharities(page: _page + 1),
                      ),
                    ],
                    if (_error != null && _charities.isNotEmpty) ...[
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

class _CharityPagination extends StatelessWidget {
  const _CharityPagination({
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

class _CharityCard extends ConsumerStatefulWidget {
  const _CharityCard({required this.charity, required this.canSave});

  final CharitySummary charity;
  final bool canSave;

  @override
  ConsumerState<_CharityCard> createState() => _CharityCardState();
}

class _CharityCardState extends ConsumerState<_CharityCard> {
  late bool _saved;
  late bool _favorite;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    _saved = widget.charity.isSaved;
    _favorite = widget.charity.isFavorite;
  }

  Future<void> _toggleSaved() async {
    if (_saving) return;
    setState(() => _saving = true);
    try {
      final repository = ref.read(charityRepositoryProvider);
      if (_saved) {
        await repository.unsaveCharity(widget.charity.id);
        if (mounted) setState(() => _saved = false);
      } else {
        final saved = await repository.saveCharity(widget.charity.id);
        if (mounted) {
          setState(() {
            _saved = true;
            _favorite = saved.isFavorite;
          });
        }
      }
    } on CharityFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final charity = widget.charity;
    return Semantics(
      container: true,
      button: true,
      label:
          '${charity.organizationName}. ${charity.locationLabel}. ${charity.isVerified ? 'Verified charity.' : ''}',
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => context.push('/charities/${charity.id}'),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    CircleAvatar(
                      radius: 25,
                      backgroundColor: Theme.of(
                        context,
                      ).colorScheme.primaryContainer,
                      child: Text(
                        charity.initials,
                        style: TextStyle(
                          color: Theme.of(
                            context,
                          ).colorScheme.onPrimaryContainer,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        charity.organizationName,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                    ),
                    if (charity.isVerified)
                      Tooltip(
                        message: 'Verified charity',
                        child: Icon(
                          Icons.verified,
                          size: 21,
                          color: Theme.of(context).colorScheme.primary,
                        ),
                      ),
                    if (widget.canSave)
                      IconButton(
                        tooltip: _saved
                            ? 'Remove saved charity'
                            : 'Save charity',
                        onPressed: _saving ? null : _toggleSaved,
                        icon: _saving
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : Icon(
                                _saved
                                    ? (_favorite
                                          ? Icons.bookmark
                                          : Icons.bookmark_added_outlined)
                                    : Icons.bookmark_border,
                                color: _saved && _favorite
                                    ? Theme.of(context).colorScheme.primary
                                    : null,
                              ),
                      ),
                  ],
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    Icon(
                      Icons.location_on_outlined,
                      size: 17,
                      color: Colors.blueGrey.shade600,
                    ),
                    const SizedBox(width: 5),
                    Expanded(
                      child: Text(
                        charity.locationLabel,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(color: Colors.blueGrey.shade700),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Expanded(
                  child: Text(
                    charity.mission.isEmpty
                        ? 'This charity has not added a public mission yet.'
                        : charity.mission,
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      color: Colors.blueGrey.shade700,
                      height: 1.45,
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Icon(
                      Icons.account_balance_wallet_outlined,
                      size: 17,
                      color: Colors.green.shade700,
                    ),
                    const SizedBox(width: 5),
                    Text(
                      '₹${charity.totalReceivedAmount.toStringAsFixed(0)} received',
                      style: TextStyle(
                        color: Colors.green.shade800,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const Spacer(),
                    const Icon(Icons.arrow_forward, size: 18),
                  ],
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
            Icon(Icons.search_off, size: 44, color: Colors.blueGrey.shade400),
            const SizedBox(height: 12),
            Text(
              'No charities match those filters.',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            const Text('Try a different name, mission, or location.'),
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
