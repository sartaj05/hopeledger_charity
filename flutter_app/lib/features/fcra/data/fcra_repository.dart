import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';

final fcraRepositoryProvider = Provider<FCRARepository>(
  (ref) => FCRARepository(ref.watch(apiClientProvider)),
);

class FCRARepository {
  FCRARepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<FCRARecord>> loadRecords() async {
    try {
      final response = await _apiClient.dio.get('/donations/fcra-verifications/');
      final data = _asMap(response.data);
      return _asList(data['results']).map(FCRARecord.fromJson).toList();
    } on DioException catch (error) {
      throw FCRAFailure(_messageFromDio(error));
    }
  }

  Future<FCRARecord> review({
    required int verificationId,
    required bool approve,
    String documentReference = '',
    String reviewNote = '',
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/donations/fcra-verifications/$verificationId/review/',
        data: {
          'action': approve ? 'APPROVE' : 'REJECT',
          'document_reference': documentReference.trim(),
          'review_note': reviewNote.trim(),
        },
      );
      return FCRARecord.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw FCRAFailure(_messageFromDio(error));
    }
  }
}

class FCRARecord {
  const FCRARecord({
    required this.id,
    required this.donationId,
    required this.transactionId,
    required this.donorEmail,
    required this.charityName,
    required this.sourceCountryCode,
    required this.declaration,
    required this.documentReference,
    required this.status,
    required this.reviewNote,
    required this.createdAt,
  });

  factory FCRARecord.fromJson(Map<String, dynamic> json) {
    return FCRARecord(
      id: int.tryParse('${json['id'] ?? 0}') ?? 0,
      donationId: int.tryParse('${json['donation_id'] ?? 0}') ?? 0,
      transactionId: '${json['transaction_id'] ?? ''}',
      donorEmail: '${json['donor_email'] ?? ''}',
      charityName: '${json['charity_name'] ?? 'Receiving charity'}',
      sourceCountryCode: '${json['source_country_code'] ?? ''}',
      declaration: '${json['donor_declaration'] ?? ''}',
      documentReference: '${json['document_reference'] ?? ''}',
      status: '${json['status'] ?? 'PENDING'}',
      reviewNote: '${json['review_note'] ?? ''}',
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}'),
    );
  }

  final int id;
  final int donationId;
  final String transactionId;
  final String donorEmail;
  final String charityName;
  final String sourceCountryCode;
  final String declaration;
  final String documentReference;
  final String status;
  final String reviewNote;
  final DateTime? createdAt;

  bool get isPending => status == 'PENDING';
}

class FCRAFailure implements Exception {
  const FCRAFailure(this.message);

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

List<Map<String, dynamic>> _asList(Object? value) {
  if (value is! List) return const <Map<String, dynamic>>[];
  return value.map(_asMap).toList();
}

String _messageFromDio(DioException error) {
  final data = _asMap(error.response?.data);
  final message = data['detail'] ?? data['message'];
  if (message != null && '$message'.trim().isNotEmpty) return '$message';
  return 'Unable to load FCRA verification records. Please try again.';
}
