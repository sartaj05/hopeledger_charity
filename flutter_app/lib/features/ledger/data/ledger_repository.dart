import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'ledger_models.dart';

final ledgerRepositoryProvider = Provider<LedgerRepository>(
  (ref) => LedgerRepository(ref.watch(apiClientProvider)),
);

class LedgerRepository {
  LedgerRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<PublicLedgerPageData> loadPage({
    required int page,
    String search = '',
    String donationType = 'ALL',
    DateTime? dateFrom,
    DateTime? dateTo,
  }) async {
    try {
      final query = <String, dynamic>{'page': page, 'page_size': 10};
      final trimmedSearch = search.trim();
      if (trimmedSearch.isNotEmpty) query['search'] = trimmedSearch;
      if (donationType != 'ALL') query['donation_type'] = donationType;
      if (dateFrom != null) query['date_from'] = _dateValue(dateFrom);
      if (dateTo != null) query['date_to'] = _dateValue(dateTo);

      final response = await _apiClient.dio.get(
        '/donations/ledger/',
        queryParameters: query,
      );
      final data = _asMap(response.data);
      final entries = _asList(
        data['results'] ?? response.data,
      ).map(PublicLedgerEntry.fromJson).toList();
      return PublicLedgerPageData(
        entries: entries,
        totalCount: _asInt(data['count'], fallback: entries.length),
        hasNext: data['next'] != null,
        hasPrevious: data['previous'] != null,
      );
    } on DioException catch (error) {
      throw LedgerFailure(_messageFromDio(error));
    }
  }

  Future<PublicLedgerEntry> loadDetail(String transactionId) async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/ledger/${Uri.encodeComponent(transactionId)}/',
      );
      return PublicLedgerEntry.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw LedgerFailure(_messageFromDio(error, detail: true));
    }
  }
}

class LedgerFailure implements Exception {
  const LedgerFailure(this.message);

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

int _asInt(Object? value, {int fallback = 0}) =>
    int.tryParse('$value') ?? fallback;

String _dateValue(DateTime value) {
  final month = value.month.toString().padLeft(2, '0');
  final day = value.day.toString().padLeft(2, '0');
  return '${value.year}-$month-$day';
}

String _messageFromDio(DioException error, {bool detail = false}) {
  final data = _asMap(error.response?.data);
  final message =
      _firstMessage(data['message']) ??
      _firstMessage(data['detail']) ??
      _firstMessage(data['non_field_errors']);
  if (message != null) return message;
  if (error.response?.statusCode == 404 && detail) {
    return 'This public ledger entry is no longer available.';
  }
  return detail
      ? 'Unable to load ledger details. Please try again.'
      : 'Unable to load the public donation ledger. Please try again.';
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
