import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:file_saver/file_saver.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'dart:typed_data';

import '../../../core/network/api_client.dart';
import '../../donor/data/donor_dashboard_models.dart';

final helpRequestRepositoryProvider = Provider<HelpRequestRepository>(
  (ref) => HelpRequestRepository(ref.watch(apiClientProvider)),
);

class HelpRequestRepository {
  HelpRequestRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<HelpRequestSummary>> loadMyRequests() async {
    try {
      final response = await _apiClient.dio.get('/help-requests/my/');
      return _asList(response.data).map(HelpRequestSummary.fromJson).toList();
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<List<HelpRequestSummary>> loadPublicRequests({
    String search = '',
    String category = '',
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/help-requests/public/',
        queryParameters: {
          if (search.trim().isNotEmpty) 'search': search.trim(),
          if (category.trim().isNotEmpty) 'category': category.trim(),
        },
      );
      return _asList(response.data)
          .map(HelpRequestSummary.fromJson)
          .where((request) => request.canReceiveDonations && !request.isBlocked)
          .toList();
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<HelpRequestPageData> loadPublicRequestPage({
    int page = 1,
    String search = '',
    String category = '',
    String state = '',
    bool? urgent,
    String ordering = 'newest',
  }) async {
    try {
      final response = await _apiClient.dio.get(
        '/help-requests/public/',
        queryParameters: {
          'page': page,
          'page_size': 10,
          if (search.trim().isNotEmpty) 'search': search.trim(),
          if (category.trim().isNotEmpty) 'category': category.trim(),
          if (state.trim().isNotEmpty) 'state': state.trim(),
          ...?(urgent == null ? null : {'urgent': urgent}),
          if (ordering.trim().isNotEmpty) 'ordering': ordering.trim(),
        },
      );
      return HelpRequestPageData.fromJson(response.data);
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<HelpRequestSummary> loadPublicRequest(int requestId) async {
    try {
      final response = await _apiClient.dio.get(
        '/help-requests/public/$requestId/',
      );
      return HelpRequestSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<void> closeRequest(int requestId) async {
    try {
      await _apiClient.dio.post('/help-requests/my/$requestId/close/');
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<HelpRequestSummary> createRequest(Map<String, dynamic> payload) async {
    try {
      final response = await _apiClient.dio.post(
        '/help-requests/my/',
        data: payload,
      );
      return HelpRequestSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<HelpRequestDocumentSummary> uploadDocument({
    required int requestId,
    required String documentType,
    required String title,
    required PlatformFile file,
  }) async {
    final fileSize = file.lengthSync() ?? await file.length();
    if (fileSize != null && fileSize > 5 * 1024 * 1024) {
      throw const HelpRequestFailure('File size must be 5 MB or smaller.');
    }

    try {
      final bytes = await file.readAsBytes();
      final response = await _apiClient.dio.post(
        '/help-requests/my/$requestId/documents/upload/',
        data: FormData.fromMap({
          'document_type': documentType,
          'title': title.trim(),
          'file': MultipartFile.fromBytes(bytes, filename: file.name),
        }),
      );
      return HelpRequestDocumentSummary.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }

  Future<String> downloadDocument({
    required int requestId,
    required HelpRequestDocumentSummary document,
  }) async {
    try {
      final response = await _apiClient.dio.get<List<int>>(
        '/help-requests/$requestId/documents/${document.id}/download/',
        options: Options(responseType: ResponseType.bytes),
      );
      final bytes = Uint8List.fromList(response.data ?? const <int>[]);
      if (bytes.isEmpty) {
        throw const HelpRequestFailure('Downloaded file is empty.');
      }

      final fileName = _fileNameFromHeaders(
        response.headers.value('content-disposition'),
        document.title,
      );
      final extension = _fileExtension(fileName);
      final name = extension == null
          ? fileName
          : fileName.substring(0, fileName.length - extension.length - 1);
      return FileSaver.instance.saveFile(
        name: name,
        bytes: bytes,
        fileExtension: extension ?? 'bin',
        mimeType: _mimeType(extension),
      );
    } on DioException catch (error) {
      throw HelpRequestFailure(_messageFromDio(error));
    }
  }
}

class HelpRequestFailure implements Exception {
  const HelpRequestFailure(this.message);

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
  return 'Unable to load your help requests. Please try again.';
}

String _fileNameFromHeaders(String? header, String fallback) {
  if (header == null) return _safeFileName(fallback);
  final match = RegExp(r'filename="?([^";]+)"?').firstMatch(header);
  return _safeFileName(match?.group(1) ?? fallback);
}

String _safeFileName(String value) {
  final clean = value.replaceAll(RegExp(r'[\\/:*?"<>|]'), '_').trim();
  return clean.isEmpty ? 'supporting-document' : clean;
}

String? _fileExtension(String fileName) {
  final dot = fileName.lastIndexOf('.');
  if (dot <= 0 || dot == fileName.length - 1) return null;
  return fileName.substring(dot + 1).toLowerCase();
}

MimeType _mimeType(String? extension) {
  switch (extension) {
    case 'pdf':
      return MimeType.pdf;
    case 'jpg':
    case 'jpeg':
      return MimeType.jpeg;
    case 'png':
      return MimeType.png;
    default:
      return MimeType.other;
  }
}
