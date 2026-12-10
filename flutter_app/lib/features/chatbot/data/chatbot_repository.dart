import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';

final chatbotRepositoryProvider = Provider<ChatbotRepository>(
  (ref) => ChatbotRepository(ref.watch(apiClientProvider)),
);

class ChatbotRepository {
  ChatbotRepository(this._apiClient);

  final ApiClient _apiClient;

  Future<ChatbotReply> ask({
    required String message,
    bool createTicket = false,
    String language = 'EN',
  }) async {
    try {
      final response = await _apiClient.dio.post(
        '/chatbot/ask/',
        data: {
          'message': message.trim(),
          'create_ticket': createTicket,
          'language': language,
        },
      );
      return ChatbotReply.fromJson(_asMap(response.data));
    } on DioException catch (error) {
      throw ChatbotFailure(_messageFromDio(error));
    }
  }
}

class ChatbotReply {
  const ChatbotReply({
    required this.reply,
    required this.intent,
    required this.suggestedActions,
    required this.ticketId,
  });

  factory ChatbotReply.fromJson(Map<String, dynamic> json) {
    return ChatbotReply(
      reply: _text(
        json['reply'],
        fallback: 'Please contact the Support center.',
      ),
      intent: _text(json['intent'], fallback: 'GENERAL'),
      suggestedActions: json['suggested_actions'] is List
          ? (json['suggested_actions'] as List)
              .map((item) => '$item')
              .toList()
          : const [],
      ticketId: json['ticket_id'] is int ? json['ticket_id'] as int : null,
    );
  }

  final String reply;
  final String intent;
  final List<String> suggestedActions;
  final int? ticketId;
}

class ChatbotFailure implements Exception {
  const ChatbotFailure(this.message);

  final String message;

  @override
  String toString() => message;
}

Map<String, dynamic> _asMap(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : <String, dynamic>{};

String _text(Object? value, {String fallback = ''}) {
  final text = '$value'.trim();
  return text.isEmpty || text == 'null' ? fallback : text;
}

String _messageFromDio(DioException error) {
  final data = error.response?.data;
  if (data is Map && data['detail'] != null) return '${data['detail']}';
  if (data is Map && data['message'] != null) return '${data['message']}';
  return 'The support assistant is unavailable. Please try again.';
}
