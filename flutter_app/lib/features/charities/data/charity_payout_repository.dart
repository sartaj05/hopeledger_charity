import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'charity_payout_models.dart';

final charityPayoutRepositoryProvider = Provider<CharityPayoutRepository>(
  (ref) => CharityPayoutRepository(ref.watch(apiClientProvider)),
);

class CharityPayoutRepository {
  CharityPayoutRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<CharityPayoutReport> loadReport({int limit = 200}) async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/charity/payout-ledger/',
        queryParameters: {'limit': limit},
      );
      return CharityPayoutReport.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityPayoutFailure(_messageFromDio(error));
    }
  }
}

class CharityPayoutFailure implements Exception {
  const CharityPayoutFailure(this.message);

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
  final value = data['detail'] ?? data['message'];
  if (value is List && value.isNotEmpty) return '${value.first}';
  if (value != null && '$value'.trim().isNotEmpty) return '$value';
  if (error.response?.statusCode == 403) {
    return 'Only an approved charity account can view payout settlement.';
  }
  return 'Unable to load the charity payout ledger. Please try again.';
}
