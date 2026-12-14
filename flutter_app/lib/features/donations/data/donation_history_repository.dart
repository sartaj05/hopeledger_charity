import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:file_saver/file_saver.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../donor/data/donor_dashboard_models.dart';
import 'refund_models.dart';

final donationHistoryRepositoryProvider = Provider<DonationHistoryRepository>(
  (ref) => DonationHistoryRepository(ref.watch(apiClientProvider)),
);

class DonationHistoryRepository {
  DonationHistoryRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<DonationSummary>> loadHistory() async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/my/',
        queryParameters: const {'page_size': 50},
      );
      return _asList(response.data).map(DonationSummary.fromJson).toList();
    } on DioException catch (error) {
      throw DonationHistoryFailure(_messageFromDio(error));
    }
  }

  Future<String> downloadReceipt(DonationSummary donation) async {
    try {
      final response = await _apiClient.dio.get<List<int>>(
        '/donations/my/${donation.id}/receipt.pdf/',
        options: Options(responseType: ResponseType.bytes),
      );
      final bytes = Uint8List.fromList(response.data ?? const <int>[]);
      if (bytes.isEmpty) {
        throw const DonationHistoryFailure('Downloaded receipt is empty.');
      }

      final fileName = _fileNameFromHeaders(
        response.headers.value('content-disposition'),
        'receipt-${donation.transactionId}.pdf',
      );
      final name = fileName.toLowerCase().endsWith('.pdf')
          ? fileName.substring(0, fileName.length - 4)
          : fileName;

      return FileSaver.instance.saveFile(
        name: name,
        bytes: bytes,
        fileExtension: 'pdf',
        mimeType: MimeType.pdf,
      );
    } on DioException catch (error) {
      throw DonationHistoryFailure(_messageFromDio(error));
    }
  }

  Future<List<RefundRequestSummary>> loadRefundRequests() async {
    try {
      final response = await _apiClient.dio.get(
        '/donations/my/refund-requests/',
      );
      return _asList(response.data).map(RefundRequestSummary.fromJson).toList();
    } on DioException catch (error) {
      throw DonationHistoryFailure(_messageFromDio(error));
    }
  }

  Future<RefundRequestSummary> requestRefund({
    required int donationId,
    required String reason,
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/my/$donationId/refund-request/',
        data: {'reason': reason.trim()},
      );
      final data = _asMap(response.data);
      return RefundRequestSummary.fromJson(_asMap(data['refund_request']));
    } on DioException catch (error) {
      throw DonationHistoryFailure(_messageFromDio(error));
    }
  }
}

class DonationHistoryFailure implements Exception {
  const DonationHistoryFailure(this.message);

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
  final message =
      _firstMessage(data['message']) ??
      _firstMessage(data['detail']) ??
      _firstMessage(data['non_field_errors']);
  if (message != null) return message;
  if (error.response?.statusCode == 401) {
    return 'Your session has expired. Please sign in again.';
  }
  return 'Unable to load your donation history. Please try again.';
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

String _fileNameFromHeaders(String? header, String fallback) {
  if (header == null) return fallback;
  final match = RegExp(r'filename="?([^";]+)"?').firstMatch(header);
  return _safeFileName(match?.group(1) ?? fallback);
}

String _safeFileName(String value) {
  final clean = value.replaceAll(RegExp(r'[\\/:*?"<>|]'), '_').trim();
  return clean.isEmpty ? 'donation-receipt.pdf' : clean;
}
