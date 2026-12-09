import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'campaign_models.dart';

final campaignRepositoryProvider = Provider<CampaignRepository>(
  (ref) => CampaignRepository(ref.watch(apiClientProvider)),
);

class CampaignRepository {
  CampaignRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<CampaignSummary>> loadPublicCampaigns() async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/public/',
        queryParameters: const {'page_size': 50},
      );
      return _asList(response.data)
          .map(CampaignSummary.fromJson)
          .where((campaign) => campaign.isActive)
          .toList();
    } on DioException catch (error) {
      throw CampaignFailure(_messageFromDio(error));
    }
  }

  Future<CampaignSummary> loadPublicCampaign(int campaignId) async {
    final campaigns = await loadPublicCampaigns();
    try {
      return campaigns.firstWhere((campaign) => campaign.id == campaignId);
    } on StateError {
      throw const CampaignFailure(
        'This campaign is no longer available publicly.',
      );
    }
  }
}

class CampaignFailure implements Exception {
  const CampaignFailure(this.message);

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

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final detail = data['detail'] ?? data['message'];
  if (detail is List && detail.isNotEmpty) return '${detail.first}';
  if (detail != null && '$detail'.trim().isNotEmpty) return '$detail';
  if (error.response?.statusCode == 404) {
    return 'This campaign is no longer available publicly.';
  }
  return 'Unable to load public campaigns. Please try again.';
}
