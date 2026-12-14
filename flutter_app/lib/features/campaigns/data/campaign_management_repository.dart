import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'campaign_models.dart';

final campaignManagementRepositoryProvider =
    Provider<CampaignManagementRepository>(
      (ref) => CampaignManagementRepository(ref.watch(apiClientProvider)),
    );

class CampaignManagementRepository {
  CampaignManagementRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<CampaignSummary>> loadMyCampaigns() async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/',
        queryParameters: const {'page_size': 50},
      );
      return _asList(response.data).map(CampaignSummary.fromJson).toList();
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignSummary> loadCampaign(int campaignId) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/$campaignId/',
      );
      return CampaignSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<void> reportCampaign({
    required int campaignId,
    required String reason,
    required String details,
  }) async {
    try {
      await _apiClient.dio.post(
        '/charities/campaigns/$campaignId/report/',
        data: {'reason': reason, 'details': details.trim()},
      );
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<void> requestMediaTakedown({
    required int attachmentId,
    required String reason,
    String requesterEmail = '',
  }) async {
    try {
      await _apiClient.dio.post(
        '/charities/impact-attachments/$attachmentId/takedown/',
        data: {
          'reason': reason.trim(),
          if (requesterEmail.trim().isNotEmpty)
            'requester_email': requesterEmail.trim(),
        },
      );
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignSummary> createCampaign({
    required String title,
    required String description,
    required double goalAmount,
    DateTime? startDate,
    DateTime? endDate,
    PlatformFile? image,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/charities/campaigns/',
        data: await _formData(
          title: title,
          description: description,
          goalAmount: goalAmount,
          startDate: startDate,
          endDate: endDate,
          image: image,
        ),
      );
      return CampaignSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignSummary> updateCampaign({
    required int campaignId,
    required String title,
    required String description,
    required double goalAmount,
    DateTime? startDate,
    DateTime? endDate,
    PlatformFile? image,
  }) async {
    try {
      final response = await _apiClient.dio.patch(
        '/charities/campaigns/$campaignId/',
        data: await _formData(
          title: title,
          description: description,
          goalAmount: goalAmount,
          startDate: startDate,
          endDate: endDate,
          image: image,
        ),
      );
      return CampaignSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<List<CampaignImpactUpdate>> loadImpactUpdates(int campaignId) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/$campaignId/impact-updates/',
        queryParameters: const {'page_size': 50},
      );
      return _asList(response.data).map(CampaignImpactUpdate.fromJson).toList();
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<List<CampaignUpdateSubscription>> loadSubscriptions() async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/subscriptions/',
        queryParameters: const {'page_size': 50},
      );
      return _asList(
        response.data,
      ).map(CampaignUpdateSubscription.fromJson).toList();
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignUpdateSubscription> loadSubscription(int campaignId) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/$campaignId/subscription/',
      );
      return CampaignUpdateSubscription.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignUpdateSubscription> subscribeToCampaign(
    int campaignId, {
    bool notifyPush = true,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/charities/campaigns/$campaignId/subscription/',
        data: {'notify_push': notifyPush},
      );
      return CampaignUpdateSubscription.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignUpdateSubscription> updateSubscription(
    int campaignId, {
    required bool notifyPush,
  }) async {
    try {
      final response = await _apiClient.dio.patch(
        '/charities/campaigns/$campaignId/subscription/',
        data: {'notify_push': notifyPush},
      );
      return CampaignUpdateSubscription.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<void> unsubscribeFromCampaign(int campaignId) async {
    try {
      await _apiClient.dio.delete(
        '/charities/campaigns/$campaignId/subscription/',
      );
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignImpactUpdate> createImpactUpdate({
    required int campaignId,
    required String title,
    required String description,
    String milestoneLabel = '',
    int milestonePercent = 0,
    double? amountSpent,
    PlatformFile? attachment,
    String attachmentType = 'PHOTO',
    String attachmentCaption = '',
    bool? attachmentIsPublic,
    String attachmentConsentStatus = 'PENDING',
    String attachmentConsentReference = '',
  }) async {
    try {
      final fields = <String, dynamic>{
        'title': title.trim(),
        'description': description.trim(),
        'milestone_label': milestoneLabel.trim(),
        'milestone_percent': milestonePercent.toString(),
      };
      if (amountSpent != null) {
        fields['amount_spent'] = amountSpent.toStringAsFixed(2);
      }
      if (attachment != null) {
        fields['attachment_file'] = MultipartFile.fromBytes(
          await attachment.readAsBytes(),
          filename: attachment.name,
        );
        fields['attachment_type'] = attachmentType;
        fields['attachment_caption'] = attachmentCaption.trim();
        fields['attachment_is_public'] =
            attachmentIsPublic ?? attachmentType == 'PHOTO';
        fields['attachment_consent_status'] = attachmentConsentStatus;
        fields['attachment_consent_reference'] = attachmentConsentReference
            .trim();
      }
      final response = await _apiClient.dio.post(
        '/charities/campaigns/$campaignId/impact-updates/',
        data: FormData.fromMap(fields),
      );
      return CampaignImpactUpdate.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<CampaignImpactAttachment> uploadImpactAttachment({
    required int updateId,
    required PlatformFile file,
    required String attachmentType,
    String caption = '',
    bool? isPublic,
    String consentStatus = 'PENDING',
    String consentReference = '',
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/charities/impact-updates/$updateId/attachments/',
        data: FormData.fromMap({
          'attachment_type': attachmentType,
          'file': MultipartFile.fromBytes(
            await file.readAsBytes(),
            filename: file.name,
          ),
          'caption': caption.trim(),
          'is_public': isPublic ?? attachmentType == 'PHOTO',
          'consent_status': consentStatus,
          'consent_reference': consentReference.trim(),
        }),
      );
      return CampaignImpactAttachment.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignManagementFailure(_messageFromDio(error));
    }
  }

  Future<FormData> _formData({
    required String title,
    required String description,
    required double goalAmount,
    required DateTime? startDate,
    required DateTime? endDate,
    required PlatformFile? image,
  }) async {
    final fields = <String, dynamic>{
      'title': title.trim(),
      'description': description.trim(),
      'goal_amount': goalAmount.toStringAsFixed(2),
    };
    if (startDate != null) fields['start_date'] = _dateValue(startDate);
    if (endDate != null) fields['end_date'] = _dateValue(endDate);

    if (image != null) {
      final fileSize = image.lengthSync() ?? await image.length();
      if (fileSize != null && fileSize > 5 * 1024 * 1024) {
        throw const CampaignManagementFailure(
          'Campaign image must be 5 MB or smaller.',
        );
      }
      final bytes = await image.readAsBytes();
      fields['image'] = MultipartFile.fromBytes(bytes, filename: image.name);
    }

    return FormData.fromMap(fields);
  }
}

class CampaignManagementFailure implements Exception {
  const CampaignManagementFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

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

String _dateValue(DateTime value) {
  final month = value.month.toString().padLeft(2, '0');
  final day = value.day.toString().padLeft(2, '0');
  return '${value.year}-$month-$day';
}

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final message =
      _firstMessage(data['message']) ??
      _firstMessage(data['detail']) ??
      _firstMessage(data['non_field_errors']) ??
      _firstMessage(data['title']) ??
      _firstMessage(data['description']) ??
      _firstMessage(data['goal_amount']) ??
      _firstMessage(data['end_date']);
  if (message != null) return message;
  if (error.response?.statusCode == 403) {
    return 'Your charity is not eligible to manage campaigns yet.';
  }
  return 'Unable to save charity campaigns. Please try again.';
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
