import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../data/charity_models.dart';
import '../data/charity_repository.dart';

class CharityDetailPage extends ConsumerStatefulWidget {
  const CharityDetailPage({required this.charityId, super.key});

  final int charityId;

  @override
  ConsumerState<CharityDetailPage> createState() => _CharityDetailPageState();
}

class _CharityDetailPageState extends ConsumerState<CharityDetailPage> {
  CharitySummary? _charity;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadCharity();
  }

  Future<void> _loadCharity() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final charity = await ref
          .read(charityRepositoryProvider)
          .loadCharity(widget.charityId);
      if (!mounted) return;
      setState(() {
        _charity = charity;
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

  @override
  Widget build(BuildContext context) {
    final charity = _charity;

    return Scaffold(
      appBar: AppBar(
        title: Text(charity?.organizationName ?? 'Charity profile'),
        actions: [
          IconButton(
            tooltip: 'Refresh profile',
            onPressed: _loading ? null : _loadCharity,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading && charity == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null && charity == null
          ? _ErrorView(message: _error!, onRetry: _loadCharity)
          : RefreshIndicator(
              onRefresh: _loadCharity,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 36),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 900),
                      child: _ProfileContent(charity: charity!),
                    ),
                  ),
                ],
              ),
            ),
    );
  }
}

class _ProfileContent extends StatelessWidget {
  const _ProfileContent({required this.charity});

  final CharitySummary charity;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                CircleAvatar(
                  radius: 34,
                  backgroundColor: colorScheme.primaryContainer,
                  child: Text(
                    charity.initials,
                    style: TextStyle(
                      fontSize: 20,
                      color: colorScheme.onPrimaryContainer,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          Text(
                            charity.organizationName,
                            style: Theme.of(context).textTheme.headlineSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                          if (charity.isVerified)
                            Chip(
                              avatar: Icon(
                                Icons.verified,
                                size: 17,
                                color: colorScheme.primary,
                              ),
                              label: const Text('Verified'),
                              side: BorderSide.none,
                              backgroundColor: colorScheme.primaryContainer,
                            ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Icon(
                            Icons.location_on_outlined,
                            size: 18,
                            color: Colors.blueGrey.shade600,
                          ),
                          const SizedBox(width: 5),
                          Expanded(child: Text(charity.locationLabel)),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'About this charity',
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 12),
                Text(
                  charity.mission.isEmpty
                      ? 'This charity has not added a public mission yet.'
                      : charity.mission,
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                    color: Colors.blueGrey.shade700,
                    height: 1.55,
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: charity.isVerified && !charity.isBlocked
              ? () => context.push('/charities/${charity.id}/donate')
              : null,
          icon: const Icon(Icons.volunteer_activism_outlined),
          label: Text(
            charity.isVerified && !charity.isBlocked
                ? 'Donate to this charity'
                : 'Donations closed',
          ),
        ),
        const SizedBox(height: 16),
        LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 620;
            final cards = [
              _InfoCard(
                icon: Icons.account_balance_wallet_outlined,
                label: 'Total received',
                value: '₹${charity.totalReceivedAmount.toStringAsFixed(0)}',
              ),
              _InfoCard(
                icon: Icons.badge_outlined,
                label: 'Registration number',
                value: charity.registrationNumber.isEmpty
                    ? 'Not published'
                    : charity.registrationNumber,
              ),
              _InfoCard(
                icon: Icons.public,
                label: 'Website',
                value: charity.website.isEmpty
                    ? 'Not published'
                    : charity.website,
              ),
            ];
            return GridView.count(
              crossAxisCount: isWide ? 3 : 1,
              crossAxisSpacing: 16,
              mainAxisSpacing: 16,
              childAspectRatio: isWide ? 1.85 : 4.4,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              children: cards,
            );
          },
        ),
      ],
    );
  }
}

class _InfoCard extends StatelessWidget {
  const _InfoCard({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Icon(icon, color: Theme.of(context).colorScheme.primary),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    label,
                    style: TextStyle(color: Colors.blueGrey.shade600),
                  ),
                  const SizedBox(height: 4),
                  SelectableText(
                    value,
                    maxLines: 2,
                    style: const TextStyle(fontWeight: FontWeight.w800),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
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
