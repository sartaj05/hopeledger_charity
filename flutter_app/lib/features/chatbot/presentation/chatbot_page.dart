import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/app_localizations.dart';
import '../data/chatbot_repository.dart';

class ChatbotPage extends ConsumerStatefulWidget {
  const ChatbotPage({super.key});

  @override
  ConsumerState<ChatbotPage> createState() => _ChatbotPageState();
}

class _ChatbotPageState extends ConsumerState<ChatbotPage> {
  final _controller = TextEditingController();
  final _scrollController = ScrollController();
  final List<_ChatMessage> _messages = [
    _ChatMessage(
      fromUser: false,
      text: '',
    ),
  ];
  bool _sending = false;
  String? _error;
  String _language = 'EN';

  @override
  void dispose() {
    _controller.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  Future<void> _send({String? value, bool createTicket = false}) async {
    final text = (value ?? _controller.text).trim();
    if (text.isEmpty || _sending) return;
    _controller.clear();
    setState(() {
      _error = null;
      _sending = true;
      _messages.add(_ChatMessage(fromUser: true, text: text));
    });
    try {
      final reply = await ref.read(chatbotRepositoryProvider).ask(
            message: text,
            createTicket: createTicket,
            language: _language,
          );
      if (!mounted) return;
      setState(() {
        _messages.add(
          _ChatMessage(
            fromUser: false,
            text: reply.reply,
            actions: reply.suggestedActions,
            ticketId: reply.ticketId,
          ),
        );
      });
      _scrollToEnd();
    } on ChatbotFailure catch (error) {
      if (!mounted) return;
      setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = context.l10n;
    if (_messages.first.text.isEmpty) {
      _messages[0] = _ChatMessage(
        fromUser: false,
        text: l10n.t('chatbot_welcome'),
      );
    }
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.t('chatbot_title')),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 8),
            child: DropdownButton<String>(
              value: _language,
              underline: const SizedBox.shrink(),
              iconEnabledColor: Theme.of(context).colorScheme.onSurface,
              items: const [
                DropdownMenuItem(value: 'EN', child: Text('EN')),
                DropdownMenuItem(value: 'HI', child: Text('हिन्दी')),
              ],
              onChanged: (value) {
                if (value != null) setState(() => _language = value);
              },
            ),
          ),
        ],
        // The assistant is intentionally policy-aware rather than an
        // unrestricted legal or tax advice bot.
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(22),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Padding(
              padding: EdgeInsets.only(left: 16, bottom: 8),
              child: Text(l10n.t('chatbot_policy')),
            ),
          ),
        ),
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              controller: _scrollController,
              padding: const EdgeInsets.fromLTRB(16, 20, 16, 16),
              itemCount: _messages.length,
              itemBuilder: (context, index) {
                final message = _messages[index];
                return _MessageBubble(
                  message: message,
                  sending: _sending,
                  onAction: (action) => _send(
                    value: action,
                    createTicket: RegExp(
                      r'support|ticket|refund',
                      caseSensitive: false,
                    ).hasMatch(action),
                  ),
                );
              },
            ),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Text(
                _error!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _controller,
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => _send(),
                      decoration: InputDecoration(
                        hintText: l10n.t('chatbot_placeholder'),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    tooltip: l10n.t('chatbot_send'),
                    onPressed: _sending ? null : _send,
                    icon: const Icon(Icons.send_outlined),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ChatMessage {
  const _ChatMessage({
    required this.fromUser,
    required this.text,
    this.actions = const [],
    this.ticketId,
  });

  final bool fromUser;
  final String text;
  final List<String> actions;
  final int? ticketId;
}

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.sending,
    required this.onAction,
  });

  final _ChatMessage message;
  final bool sending;
  final ValueChanged<String> onAction;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final l10n = context.l10n;
    return Align(
      alignment: message.fromUser
          ? Alignment.centerRight
          : Alignment.centerLeft,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 520),
        margin: const EdgeInsets.only(bottom: 14),
        child: Column(
          crossAxisAlignment: message.fromUser
              ? CrossAxisAlignment.end
              : CrossAxisAlignment.start,
          children: [
            DecoratedBox(
              decoration: BoxDecoration(
                color: message.fromUser
                    ? colorScheme.primary
                    : colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(18),
              ),
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 12,
                ),
                child: Text(
                  message.text,
                  style: TextStyle(
                    color: message.fromUser
                        ? colorScheme.onPrimary
                        : colorScheme.onSurface,
                    height: 1.45,
                  ),
                ),
              ),
            ),
            if (message.ticketId != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  l10n.format('chatbot_ticket_created', {'id': message.ticketId!}),
                  style: TextStyle(
                    color: Colors.teal.shade700,
                    fontWeight: FontWeight.w700,
                    fontSize: 12,
                  ),
                ),
              ),
            if (!message.fromUser && message.actions.isNotEmpty)
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final action in message.actions)
                    OutlinedButton(
                      onPressed: sending ? null : () => onAction(action),
                      child: Text(action),
                    ),
                ],
              ),
          ],
        ),
      ),
    );
  }
}
