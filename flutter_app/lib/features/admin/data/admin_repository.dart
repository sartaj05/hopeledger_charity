import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:file_saver/file_saver.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../campaigns/data/campaign_models.dart';
import '../../notifications/data/notification_repository.dart';
import 'admin_models.dart';

final adminRepositoryProvider = Provider<AdminRepository>(
  (ref) => AdminRepository(ref.watch(apiClientProvider)),
);

class AdminRepository {
  AdminRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<AdminOverview> loadOverview() async {
    try {
      final response = await _apiClient.dio.get('/dashboard/overview/');
      return AdminOverview.fromJson(_asMap(_asMap(response.data)['overview']));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<OperationalHealthData> loadOperationalHealth() async {
    try {
      final response = await _apiClient.dio.get(
        '/dashboard/operational-health/',
      );
      return OperationalHealthData.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<PendingApprovals> loadPendingApprovals() async {
    try {
      final response = await _apiClient.dio.get(
        '/dashboard/pending-approvals/',
      );
      return PendingApprovals.fromJson(
        _asMap(_asMap(response.data)['pending_approvals']),
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<List<AdminActivity>> loadRecentActivity({int limit = 8}) async {
    try {
      final response = await _apiClient.dio.get(
        '/dashboard/recent-activity/',
        queryParameters: {'limit': limit},
      );
      return _asList(
        _asMap(response.data)['recent_activity'],
      ).map(AdminActivity.fromJson).toList();
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<NotificationTemplateListData> loadNotificationTemplates() async {
    try {
      final response = await _apiClient.dio.get(
        '/notifications/admin/templates/',
      );
      final data = _asMap(response.data);
      return NotificationTemplateListData(
        templates: _asList(
          data['results'],
        ).map(NotificationTemplate.fromJson).toList(),
        availableTypes: _asList(
          data['available_notification_types'],
        ).map(NotificationTypeOption.fromJson).toList(),
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<NotificationTemplate> createNotificationTemplate({
    required String notificationType,
    required String titleTemplate,
    required String messageTemplate,
    required bool isActive,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/notifications/admin/templates/',
        data: {
          'notification_type': notificationType,
          'title_template': titleTemplate.trim(),
          'message_template': messageTemplate.trim(),
          'is_active': isActive,
        },
      );
      return NotificationTemplate.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<NotificationTemplate> updateNotificationTemplate(
    int templateId, {
    required String titleTemplate,
    required String messageTemplate,
    required bool isActive,
  }) async {
    try {
      final response = await _apiClient.dio.patch(
        '/notifications/admin/templates/$templateId/',
        data: {
          'title_template': titleTemplate.trim(),
          'message_template': messageTemplate.trim(),
          'is_active': isActive,
        },
      );
      return NotificationTemplate.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<NotificationDeliveryAnalytics> loadNotificationDeliveryAnalytics({
    int days = 30,
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/notifications/admin/delivery-analytics/',
        queryParameters: {'days': days},
      );
      return NotificationDeliveryAnalytics.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<CharityApprovalData> loadCharityApprovals() async {
    try {
      final response = await _apiClient.dio.get(
        '/accounts/admin/charity-accounts/',
      );
      final data = _asMap(response.data);
      return CharityApprovalData(
        summary: _asMap(data['summary']),
        pending: _asList(
          data['pending'],
        ).map(CharityApprovalRecord.fromJson).toList(),
        approved: _asList(
          data['approved'],
        ).map(CharityApprovalRecord.fromJson).toList(),
        rejected: _asList(
          data['rejected'],
        ).map(CharityApprovalRecord.fromJson).toList(),
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> approveCharity(int userId) async {
    await _post('/accounts/admin/pending-charities/$userId/approve/');
  }

  Future<void> rejectCharity(int userId, String rejectionReason) async {
    await _post(
      '/accounts/admin/pending-charities/$userId/reject/',
      data: {'rejection_reason': rejectionReason.trim()},
    );
  }

  Future<void> updateCharityFCRA(
    int charityId, {
    required String status,
    required String registrationNumber,
    required String priorPermissionReference,
    required bool acceptsForeignDonations,
  }) async {
    await _post(
      '/charities/admin/$charityId/fcra/',
      data: {
        'fcra_status': status,
        'fcra_registration_number': registrationNumber.trim(),
        'fcra_prior_permission_reference': priorPermissionReference.trim(),
        'accepts_foreign_donations': acceptsForeignDonations,
      },
    );
  }

  Future<CampaignApprovalData> loadCampaignApprovals() async {
    try {
      final response = await _apiClient.dio.get('/charities/admin/campaigns/');
      final data = _asMap(response.data);
      return CampaignApprovalData(
        summary: _asMap(data['summary']),
        pending: _campaigns(data['pending']),
        active: _campaigns(data['active']),
        rejected: _campaigns(data['rejected']),
        completed: _campaigns(data['completed']),
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> approveCampaign(int campaignId) async {
    await _post('/charities/admin/campaigns/$campaignId/approve/');
  }

  Future<void> rejectCampaign(int campaignId) async {
    await _post('/charities/admin/campaigns/$campaignId/reject/');
  }

  Future<List<CampaignContentReport>> loadCampaignContentReports({
    String? status,
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/admin/campaign-reports/',
        queryParameters: status == null ? null : {'status': status},
      );
      return _asList(
        response.data,
      ).map(CampaignContentReport.fromJson).toList();
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> reviewCampaignContentReport(
    int reportId, {
    required String status,
    String reviewerNote = '',
  }) async {
    try {
      await _apiClient.dio.patch(
        '/charities/admin/campaign-reports/$reportId/',
        data: {'status': status, 'reviewer_note': reviewerNote.trim()},
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<List<MediaTakedownRequest>> loadMediaTakedownRequests({
    String? status,
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/admin/media-takedowns/',
        queryParameters: status == null ? null : {'status': status},
      );
      return _asList(response.data).map(MediaTakedownRequest.fromJson).toList();
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> reviewMediaTakedown(
    int requestId, {
    required String status,
    String reviewerNote = '',
  }) async {
    try {
      await _apiClient.dio.patch(
        '/charities/admin/media-takedowns/$requestId/',
        data: {'status': status, 'reviewer_note': reviewerNote.trim()},
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<List<HelpRequestApprovalRecord>> loadPendingHelpRequests() async {
    try {
      final response = await _apiClient.dio.get(
        '/help-requests/admin/pending/',
      );
      return _asList(
        response.data,
      ).map(HelpRequestApprovalRecord.fromJson).toList();
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> verifyHelpRequest(int requestId, {String note = ''}) async {
    await _post(
      '/help-requests/admin/$requestId/verify/',
      data: {'note': note.trim()},
    );
  }

  Future<void> rejectHelpRequest(int requestId, String rejectionReason) async {
    await _post(
      '/help-requests/admin/$requestId/reject/',
      data: {'rejection_reason': rejectionReason.trim()},
    );
  }

  Future<FraudAlertListData> loadFraudAlerts({
    String? search,
    String? status,
    String? severity,
    String? alertType,
  }) async {
    try {
      final query = <String, dynamic>{};
      if (search != null && search.trim().isNotEmpty) {
        query['search'] = search.trim();
      }
      if (status != null && status.isNotEmpty) query['status'] = status;
      if (severity != null && severity.isNotEmpty) query['severity'] = severity;
      if (alertType != null && alertType.isNotEmpty) {
        query['alert_type'] = alertType;
      }

      final response = await _apiClient.dio.get(
        '/fraud/alerts/',
        queryParameters: query.isEmpty ? null : query,
      );
      final data = _asMap(response.data);
      return FraudAlertListData(
        summary: FraudSummary.fromJson(_asMap(data['summary'])),
        alerts: _asList(
          data['results'],
        ).map(FraudAlertRecord.fromJson).toList(),
        currentListCount: _int(data['current_list_count']),
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudAlertRecord> loadFraudAlert(int alertId) async {
    try {
      final response = await _apiClient.dio.get('/fraud/alerts/$alertId/');
      return FraudAlertRecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudSummary> loadFraudSummary() async {
    try {
      final response = await _apiClient.dio.get('/fraud/summary/');
      return FraudSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudRiskProfileListData> loadFraudRiskProfiles({
    String? search,
    String? status,
    int? minScore,
  }) async {
    try {
      final query = <String, dynamic>{};
      if (search != null && search.trim().isNotEmpty) {
        query['search'] = search.trim();
      }
      if (status != null && status.isNotEmpty) query['status'] = status;
      if (minScore != null) query['min_score'] = minScore;
      final response = await _apiClient.dio.get(
        '/fraud/risk-profiles/',
        queryParameters: query.isEmpty ? null : query,
      );
      return FraudRiskProfileListData.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<SettlementHoldRecord> reviewSettlementHold(
    int holdId, {
    required String action,
    String reviewNote = '',
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/fraud/settlement-holds/$holdId/review/',
        data: {
          'action': action,
          'review_note': reviewNote.trim(),
        },
      );
      return SettlementHoldRecord.fromJson(
        _asMap(_asMap(response.data)['hold']),
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<int> runFraudScan() async {
    try {
      final response = await _apiClient.dio.post('/fraud/scan/');
      return _int(_asMap(response.data)['created_alerts']);
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> markFraudReviewed(int alertId) async {
    await _post('/fraud/alerts/$alertId/review/');
  }

  Future<void> resolveFraud(
    int alertId, {
    required String resolutionNote,
    required bool falsePositive,
  }) async {
    await _post(
      '/fraud/alerts/$alertId/resolve/',
      data: {
        'resolution_note': resolutionNote.trim(),
        'false_positive': falsePositive,
      },
    );
  }

  Future<List<FraudRuleRecord>> loadFraudRules() async {
    try {
      final response = await _apiClient.dio.get('/fraud/rules/');
      return _asList(response.data).map(FraudRuleRecord.fromJson).toList();
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudRuleRecord> updateFraudRule(
    int ruleId, {
    bool? enabled,
    double? amountThreshold,
    int? countThreshold,
    int? lookbackHours,
    int? lookbackMinutes,
    String? severity,
    int? riskScore,
  }) async {
    try {
      final data = <String, dynamic>{};
      if (enabled != null) data['enabled'] = enabled;
      if (amountThreshold != null) {
        data['amount_threshold'] = amountThreshold;
      }
      if (countThreshold != null) data['count_threshold'] = countThreshold;
      if (lookbackHours != null) data['lookback_hours'] = lookbackHours;
      if (lookbackMinutes != null) {
        data['lookback_minutes'] = lookbackMinutes;
      }
      if (severity != null) data['severity'] = severity;
      if (riskScore != null) data['risk_score'] = riskScore;
      final response = await _apiClient.dio.patch(
        '/fraud/rules/$ruleId/',
        data: data,
      );
      return FraudRuleRecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudCaseNoteRecord> addFraudCaseNote(
    int alertId, {
    required String note,
    bool isInternal = true,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/fraud/alerts/$alertId/notes/',
        data: {'note': note.trim(), 'is_internal': isInternal},
      );
      return FraudCaseNoteRecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudAppealRecord> reviewFraudAppeal(
    int appealId, {
    required String status,
    String response = '',
  }) async {
    try {
      final result = await _apiClient.dio.patch(
        '/fraud/appeals/$appealId/',
        data: {'status': status, 'response': response.trim()},
      );
      return FraudAppealRecord.fromJson(_asMap(result.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<FraudAppealRecord> submitFraudAppeal(
    int alertId, {
    required String reason,
  }) async {
    try {
      final result = await _apiClient.dio.post(
        '/fraud/alerts/$alertId/appeals/',
        data: {'reason': reason.trim()},
      );
      return FraudAppealRecord.fromJson(_asMap(result.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<AuditLogPage> loadAuditLogs({
    int page = 1,
    String? search,
    String? severity,
    String? actionType,
  }) async {
    try {
      final query = <String, dynamic>{'page': page, 'page_size': 20};
      if (search != null && search.trim().isNotEmpty) {
        query['search'] = search.trim();
      }
      if (severity != null && severity.isNotEmpty) query['severity'] = severity;
      if (actionType != null && actionType.isNotEmpty) {
        query['action_type'] = actionType;
      }

      final response = await _apiClient.dio.get(
        '/audit/logs/',
        queryParameters: query,
      );
      final data = _asMap(response.data);
      return AuditLogPage(
        results: _asList(data['results']).map(AuditLogRecord.fromJson).toList(),
        summary: AuditLogSummary.fromJson(_asMap(data['summary'])),
        count: _int(data['count']),
        hasNext: data['next'] != null,
        hasPrevious: data['previous'] != null,
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<AuditLogRecord> loadAuditLog(int logId) async {
    try {
      final response = await _apiClient.dio.get('/audit/logs/$logId/');
      return AuditLogRecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<AnalyticsData> loadAnalytics({int days = 7}) async {
    try {
      final response = await _apiClient.dio.get(
        '/dashboard/analytics/',
        queryParameters: {'days': days},
      );
      return AnalyticsData.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<AdvancedReportData> loadAdvancedReport({
    String report = 'SUMMARY',
    String? dateFrom,
    String? dateTo,
  }) async {
    try {
      final query = <String, dynamic>{'report': report};
      if (dateFrom != null && dateFrom.isNotEmpty) {
        query['date_from'] = dateFrom;
      }
      if (dateTo != null && dateTo.isNotEmpty) {
        query['date_to'] = dateTo;
      }
      final response = await _apiClient.dio.get(
        '/dashboard/reports/',
        queryParameters: query,
      );
      return AdvancedReportData.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<String> downloadAdvancedReport({
    required String report,
    required String format,
    String? dateFrom,
    String? dateTo,
  }) async {
    try {
      final query = <String, dynamic>{'report': report, 'download': format};
      if (dateFrom != null && dateFrom.isNotEmpty) {
        query['date_from'] = dateFrom;
      }
      if (dateTo != null && dateTo.isNotEmpty) {
        query['date_to'] = dateTo;
      }
      final response = await _apiClient.dio.get<List<int>>(
        '/dashboard/reports/',
        queryParameters: query,
        options: Options(responseType: ResponseType.bytes),
      );
      final bytes = Uint8List.fromList(response.data ?? const <int>[]);
      if (bytes.isEmpty) {
        throw const AdminFailure('Downloaded report is empty.');
      }
      return FileSaver.instance.saveFile(
        name: 'hopeledger-${report.toLowerCase()}-report',
        bytes: bytes,
        fileExtension: format,
        mimeType: format == 'pdf' ? MimeType.pdf : MimeType.other,
      );
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<ReviewQueueData> loadReviewQueue({String? targetType}) async {
    try {
      final response = await _apiClient.dio.get(
        '/audit/review-queue/',
        queryParameters: targetType == null
            ? null
            : {'target_type': targetType},
      );
      return ReviewQueueData.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<ReviewAssignmentRecord> assignReview({
    required String targetType,
    required int targetId,
    required int assignedToId,
    int priority = 0,
    String notes = '',
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/audit/review-queue/',
        data: {
          'target_type': targetType,
          'target_id': targetId,
          'assigned_to_id': assignedToId,
          'priority': priority,
          'notes': notes.trim(),
        },
      );
      return ReviewAssignmentRecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<ReviewAssignmentRecord> updateReview(
    int assignmentId, {
    String? status,
    int? assignedToId,
    String? notes,
  }) async {
    try {
      final data = <String, dynamic>{};
      if (status != null) data['status'] = status;
      if (assignedToId != null) data['assigned_to_id'] = assignedToId;
      if (notes != null) data['notes'] = notes.trim();
      final response = await _apiClient.dio.patch(
        '/audit/review-queue/$assignmentId/',
        data: data,
      );
      return ReviewAssignmentRecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<Map<String, dynamic>> bulkReview({
    required String action,
    required List<Map<String, dynamic>> items,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/audit/review-queue/bulk-action/',
        data: {'action': action, 'items': items},
      );
      return _asMap(response.data);
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }

  Future<void> _post(String path, {Object? data}) async {
    try {
      await _apiClient.dio.post(path, data: data);
    } on DioException catch (error) {
      throw AdminFailure(_messageFromDio(error));
    }
  }
}

class FraudAlertListData {
  const FraudAlertListData({
    required this.summary,
    required this.alerts,
    required this.currentListCount,
  });

  final FraudSummary summary;
  final List<FraudAlertRecord> alerts;
  final int currentListCount;
}

class AdminFailure implements Exception {
  const AdminFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

List<CampaignSummary> _campaigns(Object? value) =>
    _asList(value).map(CampaignSummary.fromJson).toList();

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is List) return value.map(_asMap).toList();
  if (value is Map) {
    final results = value['results'];
    if (results is List) return results.map(_asMap).toList();
  }
  return const [];
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

int _int(Object? value) => int.tryParse('$value') ?? 0;

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final message =
      _firstMessage(data['message']) ??
      _firstMessage(data['detail']) ??
      _firstMessage(data['non_field_errors']);
  if (message != null) return message;
  if (error.response?.statusCode == 403) {
    return 'You do not have permission to access this administration feature.';
  }
  return 'Unable to load administration data. Please try again.';
}

String? _firstMessage(Object? value) {
  if (value is List && value.isNotEmpty) return _firstMessage(value.first);
  if (value is Map) {
    return _firstMessage(value['message']) ??
        _firstMessage(value['detail']) ??
        _firstMessage(value['non_field_errors']);
  }
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}
