import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../donor/data/donor_dashboard_models.dart';

final notificationRepositoryProvider = Provider<NotificationRepository>(
  (ref) => NotificationRepository(ref.watch(apiClientProvider)),
);

class NotificationRepository {
  NotificationRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<NotificationPageData> load({
    String search = '',
    NotificationFilter filter = NotificationFilter.all,
    String notificationType = '',
  }) async {
    final query = <String, dynamic>{};
    if (search.trim().isNotEmpty) query['search'] = search.trim();
    if (filter == NotificationFilter.unread) query['is_read'] = 'false';
    if (filter == NotificationFilter.read) query['is_read'] = 'true';
    if (notificationType.trim().isNotEmpty && notificationType != 'ALL') {
      query['notification_type'] = notificationType;
    }

    try {
      final response = await _apiClient.dio.get(
        '/notifications/',
        queryParameters: query,
      );
      final data = _asMap(response.data);
      final results = data['results'];
      final notifications = results is List
          ? results.map(_asMap).map(NotificationSummary.fromJson).toList()
          : <NotificationSummary>[];
      final types = data['notification_types'];
      final notificationTypes = types is List
          ? types.map(_asMap).map(NotificationTypeOption.fromJson).toList()
          : <NotificationTypeOption>[];

      return NotificationPageData(
        notifications: notifications,
        unreadCount: int.tryParse('${data['unread_count'] ?? 0}') ?? 0,
        notificationTypes: notificationTypes,
      );
    } on DioException catch (error) {
      throw NotificationFailure(_messageFromDio(error));
    }
  }

  Future<NotificationSummary> markRead(int notificationId) async {
    try {
      final response = await _apiClient.dio.post(
        '/notifications/$notificationId/read/',
      );
      final data = _asMap(response.data);
      return NotificationSummary.fromJson(_asMap(data['notification']));
    } on DioException catch (error) {
      throw NotificationFailure(_messageFromDio(error));
    }
  }

  Future<int> markAllRead() async {
    try {
      final response = await _apiClient.dio.post('/notifications/read-all/');
      final data = _asMap(response.data);
      return int.tryParse('${data['updated_count'] ?? 0}') ?? 0;
    } on DioException catch (error) {
      throw NotificationFailure(_messageFromDio(error));
    }
  }

  Future<void> delete(int notificationId) async {
    try {
      await _apiClient.dio.delete('/notifications/$notificationId/');
    } on DioException catch (error) {
      throw NotificationFailure(_messageFromDio(error));
    }
  }
}

enum NotificationFilter { all, unread, read }

class NotificationPageData {
  const NotificationPageData({
    required this.notifications,
    required this.unreadCount,
    required this.notificationTypes,
  });

  final List<NotificationSummary> notifications;
  final int unreadCount;
  final List<NotificationTypeOption> notificationTypes;

  int get readCount => notifications.where((item) => item.isRead).length;
}

class NotificationTypeOption {
  const NotificationTypeOption({required this.value, required this.label});

  factory NotificationTypeOption.fromJson(Map<String, dynamic> json) {
    return NotificationTypeOption(
      value: '${json['value'] ?? ''}',
      label: '${json['label'] ?? json['value'] ?? ''}',
    );
  }

  final String value;
  final String label;
}

class NotificationFailure implements Exception {
  const NotificationFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final detail = data['detail'] ?? data['message'];
  if (detail is List && detail.isNotEmpty) return '${detail.first}';
  if (detail != null && '$detail'.trim().isNotEmpty) return '$detail';
  return 'Unable to update notifications. Please try again.';
}
