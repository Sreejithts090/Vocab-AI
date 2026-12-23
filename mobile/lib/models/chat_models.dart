class ChatSourceModel {
  const ChatSourceModel({
    required this.title,
    required this.sourceType,
    required this.excerpt,
    required this.similarity,
  });

  final String title;
  final String sourceType;
  final String excerpt;
  final double similarity;

  factory ChatSourceModel.fromJson(Map<String, dynamic> json) {
    return ChatSourceModel(
      title: json['title'] as String? ?? 'Source',
      sourceType: json['source_type'] as String? ?? 'faq',
      excerpt: json['excerpt'] as String? ?? '',
      similarity: (json['similarity'] as num?)?.toDouble() ?? 0.0,
    );
  }
}

class ChatMessage {
  const ChatMessage({
    required this.id,
    required this.text,
    required this.isUser,
    required this.timestamp,
    this.sources = const [],
    this.isError = false,
  });

  final String id;
  final String text;
  final bool isUser;
  final DateTime timestamp;
  final List<ChatSourceModel> sources;
  final bool isError;
}
