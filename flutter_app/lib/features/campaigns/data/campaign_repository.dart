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

  Future<CampaignPageData> loadPublicCampaignPage({
    int page = 1,
    String search = '',
    String state = '',
    String ordering = 'newest',
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/public/',
        queryParameters: {
          'page': page,
          'page_size': 10,
          if (search.trim().isNotEmpty) 'search': search.trim(),
          if (state.trim().isNotEmpty) 'state': state.trim(),
          if (ordering.trim().isNotEmpty) 'ordering': ordering.trim(),
        },
      );
      return CampaignPageData.fromJson(response.data);
    } on DioException catch (error) {
      throw CampaignFailure(_messageFromDio(error));
    }
  }

  Future<List<CampaignSummary>> loadPublicCampaigns() async {
    final page = await loadPublicCampaignPage();
    return page.campaigns.where((campaign) => campaign.isActive).toList();
  }

  Future<CampaignSummary> loadPublicCampaign(int campaignId) async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/campaigns/public/$campaignId/',
      );
      return CampaignSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CampaignFailure(_messageFromDio(error));
    }
  }
}

class CampaignFailure implements Exception {
  const CampaignFailure(this.message);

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
  if (error.response?.statusCode == 404) {
    return 'This campaign is no longer available publicly.';
  }
  return 'Unable to load public campaigns. Please try again.';
}
