import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api_client.dart';
import '../../models/chat_models.dart';

class ChatState {
  const ChatState({
    this.messages = const [],
    this.isSending = false,
  });

  final List<ChatMessage> messages;
  final bool isSending;

  ChatState copyWith({
    List<ChatMessage>? messages,
    bool? isSending,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      isSending: isSending ?? this.isSending,
    );
  }
}

class ChatController extends StateNotifier<ChatState> {
  ChatController(this._ref)
      : super(
          ChatState(
            messages: [
              ChatMessage(
                id: 'welcome',
                text:
                    'Hi! I\'m your Vocab AI Tutor. Ask me about today\'s word, synonym nuances, interview phrasing, or how streaks & goals work.',
                isUser: false,
                timestamp: DateTime.now(),
              ),
            ],
          ),
        );

  final Ref _ref;

  Future<void> sendMessage({
    required String text,
    String? wordId,
  }) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || state.isSending) return;

    final userMsg = ChatMessage(
      id: DateTime.now().microsecondsSinceEpoch.toString(),
      text: trimmed,
      isUser: true,
      timestamp: DateTime.now(),
    );

    state = state.copyWith(
      messages: [...state.messages, userMsg],
      isSending: true,
    );

    try {
      final api = _ref.read(apiClientProvider).dio;
      final res = await api.post<Map<String, dynamic>>(
        '/chat',
        data: {
          'message': trimmed,
          if (wordId != null) 'word_id': wordId,
        },
      );
      final data = res.data!;
      final sources = (data['sources'] as List<dynamic>? ?? [])
          .map((s) => ChatSourceModel.fromJson(s as Map<String, dynamic>))
          .toList();

      final botMsg = ChatMessage(
        id: 'bot_${DateTime.now().microsecondsSinceEpoch}',
        text: data['answer'] as String? ?? 'No response received.',
        isUser: false,
        timestamp: DateTime.now(),
        sources: sources,
      );

      state = state.copyWith(
        messages: [...state.messages, botMsg],
        isSending: false,
      );
    } catch (e) {
      final errorMsg = ChatMessage(
        id: 'err_${DateTime.now().microsecondsSinceEpoch}',
        text: extractApiError(e),
        isUser: false,
        timestamp: DateTime.now(),
        isError: true,
      );
      state = state.copyWith(
        messages: [...state.messages, errorMsg],
        isSending: false,
      );
    }
  }

  void clearConversation() {
    state = ChatState(
      messages: [
        ChatMessage(
          id: 'welcome_${DateTime.now().millisecondsSinceEpoch}',
          text:
              'Conversation cleared. What word or Vocab AI question can I help with?',
          isUser: false,
          timestamp: DateTime.now(),
        ),
      ],
    );
  }
}

final chatControllerProvider =
    StateNotifierProvider<ChatController, ChatState>(
  (ref) => ChatController(ref),
);
