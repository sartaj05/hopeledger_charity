import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../donor/data/donor_dashboard_models.dart';
import '../data/notification_repository.dart';

class NotificationsPage extends ConsumerStatefulWidget {
  const NotificationsPage({super.key});

  @override
  ConsumerState<NotificationsPage> createState() => _NotificationsPageState();
}

class _NotificationsPageState extends ConsumerState<NotificationsPage> {
  final _searchController = TextEditingController();
  NotificationPageData? _data;
  NotificationFilter _filter = NotificationFilter.all;
  String _notificationType = 'ALL';
  bool _loading = true;
  String? _error;
  String? _success;
  int? _actionNotificationId;
  bool _markingAll = false;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadNotifications);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadNotifications() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final data = await ref
          .read(notificationRepositoryProvider)
          .load(
            search: _searchController.text,
            filter: _filter,
            notificationType: _notificationType,
          );
      if (!mounted) return;
      setState(() {
        _data = data;
        _loading = false;
      });
    } on NotificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _markRead(NotificationSummary notification) async {
    if (notification.isRead) return;
    setState(() {
      _actionNotificationId = notification.id;
      _error = null;
      _success = null;
    });

    try {
      await ref.read(notificationRepositoryProvider).markRead(notification.id);
      if (!mounted) return;
      setState(() {
        _actionNotificationId = null;
        _success = 'Notification marked as read.';
      });
      await _loadNotifications();
    } on NotificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _actionNotificationId = null;
        _error = error.message;
      });
    }
  }

  Future<void> _markAllRead() async {
    if ((_data?.unreadCount ?? 0) == 0) return;
    setState(() {
      _markingAll = true;
      _error = null;
      _success = null;
    });

    try {
      final count = await ref
          .read(notificationRepositoryProvider)
          .markAllRead();
      if (!mounted) return;
      setState(() {
        _markingAll = false;
        _success =
            '$count notification${count == 1 ? '' : 's'} marked as read.';
      });
      await _loadNotifications();
    } on NotificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _markingAll = false;
        _error = error.message;
      });
    }
  }

  Future<void> _deleteNotification(NotificationSummary notification) async {
    final shouldDelete = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete notification?'),
        content: const Text(
          'This notification will be removed from your notification center.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );

    if (shouldDelete != true) return;
    setState(() {
      _actionNotificationId = notification.id;
      _error = null;
      _success = null;
    });

    try {
      await ref.read(notificationRepositoryProvider).delete(notification.id);
      if (!mounted) return;
      setState(() {
        _actionNotificationId = null;
        _success = 'Notification deleted.';
      });
      await _loadNotifications();
    } on NotificationFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _actionNotificationId = null;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = _data;

    return Scaffold(
      appBar: AppBar(title: const Text('Notification center')),
      body: _loading && data == null
          ? const Center(child: CircularProgressIndicator())
          : SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 960),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          'Stay up to date',
                          style: Theme.of(context).textTheme.headlineMedium
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Approval updates, donation alerts, and system messages from your HopeLedger account.',
                          style: Theme.of(context).textTheme.bodyLarge
                              ?.copyWith(color: Colors.blueGrey.shade700),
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
                        _FilterCard(
                          searchController: _searchController,
                          filter: _filter,
                          notificationType: _notificationType,
                          notificationTypes: data?.notificationTypes ?? const [],
                          loading: _loading,
                          onFilterChanged: (filter) {
                            setState(() => _filter = filter);
                            _loadNotifications();
                          },
                          onTypeChanged: (type) {
                            setState(() => _notificationType = type);
                            _loadNotifications();
                          },
                          onSearch: _loadNotifications,
                          onRefresh: _loadNotifications,
                          onMarkAll: _markAllRead,
                          markingAll: _markingAll,
                          unreadCount: data?.unreadCount ?? 0,
                        ),
                        const SizedBox(height: 20),
                        if (data != null)
                          LayoutBuilder(
                            builder: (context, constraints) {
                              final columns = constraints.maxWidth >= 700
                                  ? 3
                                  : 1;
                              final width =
                                  (constraints.maxWidth - (columns - 1) * 14) /
                                  columns;
                              final cards = [
                                _SummaryItem(
                                  label: 'Total shown',
                                  value: '${data.notifications.length}',
                                  icon: Icons.notifications_none_outlined,
                                ),
                                _SummaryItem(
                                  label: 'Unread',
                                  value: '${data.unreadCount}',
                                  icon: Icons.mark_email_unread_outlined,
                                ),
                                _SummaryItem(
                                  label: 'Read shown',
                                  value: '${data.readCount}',
                                  icon: Icons.mark_email_read_outlined,
                                ),
                              ];
                              return Wrap(
                                spacing: 14,
                                runSpacing: 14,
                                children: [
                                  for (final item in cards)
                                    SizedBox(
                                      width: width,
                                      child: _SummaryCard(item: item),
                                    ),
                                ],
                              );
                            },
                          ),
                        const SizedBox(height: 20),
                        _NotificationList(
                          notifications: data?.notifications ?? const [],
                          actionNotificationId: _actionNotificationId,
                          onMarkRead: _markRead,
                          onDelete: _deleteNotification,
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

class _FilterCard extends StatelessWidget {
  const _FilterCard({
    required this.searchController,
    required this.filter,
    required this.notificationType,
    required this.notificationTypes,
    required this.loading,
    required this.onFilterChanged,
    required this.onTypeChanged,
    required this.onSearch,
    required this.onRefresh,
    required this.onMarkAll,
    required this.markingAll,
    required this.unreadCount,
  });

  final TextEditingController searchController;
  final NotificationFilter filter;
  final String notificationType;
  final List<NotificationTypeOption> notificationTypes;
  final bool loading;
  final ValueChanged<NotificationFilter> onFilterChanged;
  final ValueChanged<String> onTypeChanged;
  final VoidCallback onSearch;
  final VoidCallback onRefresh;
  final VoidCallback onMarkAll;
  final bool markingAll;
  final int unreadCount;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            LayoutBuilder(
              builder: (context, constraints) {
                final wide = constraints.maxWidth >= 680;
                final fieldWidth = wide
                    ? (constraints.maxWidth - 14 - 180) * 0.65
                    : constraints.maxWidth;
                final filterWidth = wide
                    ? (constraints.maxWidth - 14 - 180) * 0.35
                    : constraints.maxWidth;
                final fields = [
                  SizedBox(
                    width: fieldWidth,
                    child: TextField(
                      controller: searchController,
                      onSubmitted: (_) => onSearch(),
                      decoration: const InputDecoration(
                        labelText: 'Search notifications',
                        prefixIcon: Icon(Icons.search),
                      ),
                    ),
                  ),
                  SizedBox(
                    width: filterWidth,
                    child: DropdownButtonFormField<NotificationFilter>(
                      initialValue: filter,
                      decoration: const InputDecoration(labelText: 'Status'),
                      items: const [
                        DropdownMenuItem(
                          value: NotificationFilter.all,
                          child: Text('All notifications'),
                        ),
                        DropdownMenuItem(
                          value: NotificationFilter.unread,
                          child: Text('Unread only'),
                        ),
                        DropdownMenuItem(
                          value: NotificationFilter.read,
                          child: Text('Read only'),
                        ),
                      ],
                      onChanged: (value) {
                        if (value != null) onFilterChanged(value);
                      },
                    ),
                  ),
                ];
                return wide
                    ? Row(
                        children: [
                          fields[0],
                          const SizedBox(width: 14),
                          fields[1],
                        ],
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          fields[0],
                          const SizedBox(height: 12),
                          fields[1],
                        ],
                      );
              },
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: notificationType,
              decoration: const InputDecoration(labelText: 'Notification type'),
              items: [
                const DropdownMenuItem(value: 'ALL', child: Text('All types')),
                for (final type in notificationTypes)
                  DropdownMenuItem(value: type.value, child: Text(type.label)),
              ],
              onChanged: (value) {
                if (value != null) onTypeChanged(value);
              },
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                FilledButton.icon(
                  onPressed: loading ? null : onSearch,
                  icon: const Icon(Icons.search),
                  label: const Text('Search'),
                ),
                OutlinedButton.icon(
                  onPressed: loading ? null : onRefresh,
                  icon: const Icon(Icons.refresh),
                  label: const Text('Refresh'),
                ),
                OutlinedButton.icon(
                  onPressed: markingAll || unreadCount == 0 ? null : onMarkAll,
                  icon: markingAll
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.done_all),
                  label: const Text('Mark all read'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _NotificationList extends StatelessWidget {
  const _NotificationList({
    required this.notifications,
    required this.actionNotificationId,
    required this.onMarkRead,
    required this.onDelete,
  });

  final List<NotificationSummary> notifications;
  final int? actionNotificationId;
  final ValueChanged<NotificationSummary> onMarkRead;
  final ValueChanged<NotificationSummary> onDelete;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: notifications.isEmpty
            ? const Padding(
                padding: EdgeInsets.all(28),
                child: Column(
                  children: [
                    Icon(Icons.notifications_off_outlined, size: 48),
                    SizedBox(height: 12),
                    Text(
                      'No notifications found.',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
              )
            : Column(
                children: [
                  for (final notification in notifications)
                    _NotificationTile(
                      notification: notification,
                      busy: actionNotificationId == notification.id,
                      onMarkRead: () => onMarkRead(notification),
                      onDelete: () => onDelete(notification),
                    ),
                ],
              ),
      ),
    );
  }
}

class _NotificationTile extends StatelessWidget {
  const _NotificationTile({
    required this.notification,
    required this.busy,
    required this.onMarkRead,
    required this.onDelete,
  });

  final NotificationSummary notification;
  final bool busy;
  final VoidCallback onMarkRead;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: notification.isRead ? Colors.white : AppTheme.pageBackground,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.blueGrey.shade100),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                notification.isRead
                    ? Icons.notifications_none_outlined
                    : Icons.notifications_active_outlined,
                color: notification.isRead ? Colors.blueGrey : AppTheme.primary,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      notification.title,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 5),
                    Text(notification.message),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      children: [
                        _Tag(
                          label: notification.isRead ? 'READ' : 'NEW',
                          highlighted: !notification.isRead,
                        ),
                        if (notification.notificationType != null)
                          _Tag(label: notification.notificationType!),
                        Text(
                          _date(notification.createdAt),
                          style: Theme.of(context).textTheme.bodySmall
                              ?.copyWith(color: Colors.blueGrey.shade600),
                        ),
                      ],
                    ),
                    if (notification.targetModel != null) ...[
                      const SizedBox(height: 6),
                      Text(
                        'Target: ${notification.targetModel} #${notification.targetId ?? 'N/A'}',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: Colors.blueGrey.shade600,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              if (!notification.isRead)
                OutlinedButton.icon(
                  onPressed: busy ? null : onMarkRead,
                  icon: const Icon(Icons.done, size: 17),
                  label: const Text('Mark read'),
                ),
              TextButton.icon(
                onPressed: busy ? null : onDelete,
                icon: const Icon(Icons.delete_outline, size: 17),
                label: const Text('Delete'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _SummaryItem {
  const _SummaryItem({
    required this.label,
    required this.value,
    required this.icon,
  });

  final String label;
  final String value;
  final IconData icon;
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.item});

  final _SummaryItem item;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Icon(item.icon, color: AppTheme.primary),
            const SizedBox(width: 12),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(item.label),
                const SizedBox(height: 4),
                Text(
                  item.value,
                  style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Tag extends StatelessWidget {
  const _Tag({required this.label, this.highlighted = false});

  final String label;
  final bool highlighted;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: highlighted ? AppTheme.primary : Colors.blueGrey.shade100,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: highlighted ? Colors.white : Colors.blueGrey.shade700,
          fontSize: 11,
          fontWeight: FontWeight.w800,
        ),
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

String _date(DateTime? value) {
  if (value == null) return 'Recently';
  final day = value.day.toString().padLeft(2, '0');
  final month = value.month.toString().padLeft(2, '0');
  return '$day/$month/${value.year}';
}
