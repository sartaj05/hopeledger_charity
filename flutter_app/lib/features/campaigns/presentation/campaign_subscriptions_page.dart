import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../data/campaign_management_repository.dart';
import '../data/campaign_models.dart';

class CampaignSubscriptionsPage extends ConsumerStatefulWidget {
  const CampaignSubscriptionsPage({super.key});

  @override
  ConsumerState<CampaignSubscriptionsPage> createState() =>
      _CampaignSubscriptionsPageState();
}

class _CampaignSubscriptionsPageState
    extends ConsumerState<CampaignSubscriptionsPage> {
  List<CampaignUpdateSubscription> _subscriptions = const [];
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadSubscriptions);
  }

  Future<void> _loadSubscriptions() async {
    if (mounted) setState(() => _loading = true);
    try {
      final subscriptions = await ref
          .read(campaignManagementRepositoryProvider)
          .loadSubscriptions();
      if (!mounted) return;
      setState(() {
        _subscriptions = subscriptions;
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

  Future<void> _togglePush(
    CampaignUpdateSubscription subscription,
    bool value,
  ) async {
    try {
      final updated = await ref
          .read(campaignManagementRepositoryProvider)
          .updateSubscription(subscription.campaignId, notifyPush: value);
      if (!mounted) return;
      setState(() {
        _subscriptions = _subscriptions
            .map(
              (item) => item.campaignId == updated.campaignId ? updated : item,
            )
            .toList();
      });
    } on CampaignManagementFailure catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
  }

  Future<void> _unsubscribe(CampaignUpdateSubscription subscription) async {
    try {
      await ref
          .read(campaignManagementRepositoryProvider)
          .unsubscribeFromCampaign(subscription.campaignId);
      if (!mounted) return;
      setState(
        () => _subscriptions = _subscriptions
            .where((item) => item.campaignId != subscription.campaignId)
            .toList(),
      );
    } on CampaignManagementFailure catch (error) {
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
      appBar: AppBar(title: const Text('Campaign update subscriptions')),
      body: RefreshIndicator(
        onRefresh: _loadSubscriptions,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 40),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 900),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Stay close to the campaigns you support.',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Manage campaign update subscriptions and push delivery preferences.',
                      style: TextStyle(color: Colors.blueGrey.shade700),
                    ),
                    const SizedBox(height: 20),
                    if (_loading && _subscriptions.isEmpty)
                      const Center(child: CircularProgressIndicator())
                    else if (_error != null && _subscriptions.isEmpty)
                      _SubscriptionMessage(
                        message: _error!,
                        onRetry: _loadSubscriptions,
                      )
                    else if (_subscriptions.isEmpty)
                      const _SubscriptionMessage(
                        message:
                            'You are not following any campaign updates yet.',
                      )
                    else
                      ..._subscriptions.map(
                        (subscription) => Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          child: ListTile(
                            leading: const CircleAvatar(
                              child: Icon(Icons.campaign_outlined),
                            ),
                            title: Text(
                              subscription.campaignTitle.isEmpty
                                  ? 'Campaign #${subscription.campaignId}'
                                  : subscription.campaignTitle,
                            ),
                            subtitle: Text(
                              subscription.charityName.isEmpty
                                  ? 'Campaign updates'
                                  : subscription.charityName,
                            ),
                            onTap: () => context.push(
                              '/campaigns/${subscription.campaignId}',
                            ),
                            trailing: PopupMenuButton<String>(
                              tooltip: 'Subscription options',
                              onSelected: (value) {
                                if (value == 'unfollow') {
                                  _unsubscribe(subscription);
                                }
                              },
                              itemBuilder: (context) => const [
                                PopupMenuItem(
                                  value: 'unfollow',
                                  child: Text('Unfollow'),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    if (_subscriptions.isNotEmpty)
                      ..._subscriptions.map(
                        (subscription) => SwitchListTile(
                          value: subscription.notifyPush,
                          onChanged: (value) =>
                              _togglePush(subscription, value),
                          title: Text(
                            'Push notifications for ${subscription.campaignTitle.isEmpty ? 'campaign #${subscription.campaignId}' : subscription.campaignTitle}',
                          ),
                          subtitle: const Text(
                            'Receive new impact updates on this device.',
                          ),
                        ),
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

class _SubscriptionMessage extends StatelessWidget {
  const _SubscriptionMessage({required this.message, this.onRetry});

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
