import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:file_saver/file_saver.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import 'charity_models.dart';

final charityVerificationRepositoryProvider =
    Provider<CharityVerificationRepository>(
      (ref) => CharityVerificationRepository(ref.watch(apiClientProvider)),
    );

class CharityVerificationRepository {
  CharityVerificationRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<List<CharityVerificationDocument>> loadDocuments() async {
    try {
      final response = await _apiClient.dio.get(
        '/charities/verification-documents/',
      );
      return _asList(
        response.data,
      ).map(CharityVerificationDocument.fromJson).toList();
    } on DioException catch (error) {
      throw CharityVerificationFailure(_messageFromDio(error));
    }
  }

  Future<CharityVerificationDocument> uploadDocument({
    required String documentType,
    required String title,
    required PlatformFile file,
  }) async {
    final fileSize = file.lengthSync() ?? await file.length();
    if (fileSize != null && fileSize > 10 * 1024 * 1024) {
      throw const CharityVerificationFailure(
        'File size must be 10 MB or smaller.',
      );
    }

    try {
      final bytes = await file.readAsBytes();
      final response = await _apiClient.dio.post(
        '/charities/verification-documents/',
        data: FormData.fromMap({
          'document_type': documentType,
          'title': title.trim(),
          'file': MultipartFile.fromBytes(bytes, filename: file.name),
        }),
      );
      return CharityVerificationDocument.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw CharityVerificationFailure(_messageFromDio(error));
    }
  }

  Future<String> downloadDocument(CharityVerificationDocument document) async {
    try {
      final response = await _apiClient.dio.get<List<int>>(
        '/charities/verification-documents/${document.id}/download/',
        options: Options(responseType: ResponseType.bytes),
      );
      final bytes = Uint8List.fromList(response.data ?? const <int>[]);
      if (bytes.isEmpty) {
        throw const CharityVerificationFailure('Downloaded document is empty.');
      }

      final fileName = _fileNameFromHeaders(
        response.headers.value('content-disposition'),
        document.title,
      );
      final extension = _fileExtension(fileName) ?? 'bin';
      final name = fileName.toLowerCase().endsWith('.$extension')
          ? fileName.substring(0, fileName.length - extension.length - 1)
          : fileName;
      return FileSaver.instance.saveFile(
        name: name,
        bytes: bytes,
        fileExtension: extension,
        mimeType: _mimeType(extension),
      );
    } on DioException catch (error) {
      throw CharityVerificationFailure(_messageFromDio(error));
    }
  }
}

class CharityVerificationFailure implements Exception {
  const CharityVerificationFailure(this.message);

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
      _firstMessage(data['non_field_errors']) ??
      _firstMessage(data['file']) ??
      _firstMessage(data['title']) ??
      _firstMessage(data['document_type']);
  if (message != null) return message;
  if (error.response?.statusCode == 404) {
    return 'This charity verification document is no longer available.';
  }
  if (error.response?.statusCode == 403) {
    return 'You do not have permission to access this document.';
  }
  return 'Unable to load charity verification documents. Please try again.';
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
  if (header == null) return _safeFileName(fallback);
  final match = RegExp(r'filename="?([^";]+)"?').firstMatch(header);
  return _safeFileName(match?.group(1) ?? fallback);
}

String _safeFileName(String value) {
  final clean = value.replaceAll(RegExp(r'[\\/:*?"<>|]'), '_').trim();
  return clean.isEmpty ? 'charity-verification-document' : clean;
}

String? _fileExtension(String fileName) {
  final dot = fileName.lastIndexOf('.');
  if (dot <= 0 || dot == fileName.length - 1) return null;
  return fileName.substring(dot + 1).toLowerCase();
}

MimeType _mimeType(String extension) {
  switch (extension) {
    case 'pdf':
      return MimeType.pdf;
    case 'jpg':
    case 'jpeg':
      return MimeType.jpeg;
    case 'png':
      return MimeType.png;
    case 'webp':
      return MimeType.webp;
    default:
      return MimeType.other;
  }
}
