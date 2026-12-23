class WordModel {
  const WordModel({
    required this.id,
    required this.word,
    required this.pronunciation,
    required this.partOfSpeech,
    required this.definition,
    required this.synonyms,
    required this.antonyms,
    required this.interviewExample,
    required this.examExample,
    required this.dailyLifeExample,
    required this.difficulty,
    required this.sourceName,
    required this.isCompleted,
    this.featuredDate,
  });

  final String id;
  final String word;
  final String pronunciation;
  final String partOfSpeech;
  final String definition;
  final List<String> synonyms;
  final List<String> antonyms;
  final String interviewExample;
  final String examExample;
  final String dailyLifeExample;
  final String difficulty;
  final String sourceName;
  final bool isCompleted;
  final String? featuredDate;

  WordModel copyWith({bool? isCompleted}) {
    return WordModel(
      id: id,
      word: word,
      pronunciation: pronunciation,
      partOfSpeech: partOfSpeech,
      definition: definition,
      synonyms: synonyms,
      antonyms: antonyms,
      interviewExample: interviewExample,
      examExample: examExample,
      dailyLifeExample: dailyLifeExample,
      difficulty: difficulty,
      sourceName: sourceName,
      isCompleted: isCompleted ?? this.isCompleted,
      featuredDate: featuredDate,
    );
  }

  factory WordModel.fromJson(Map<String, dynamic> json) {
    return WordModel(
      id: json['id'] as String,
      word: json['word'] as String,
      pronunciation: json['pronunciation'] as String? ?? '',
      partOfSpeech: json['part_of_speech'] as String? ?? '',
      definition: json['definition'] as String,
      synonyms: (json['synonyms'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      antonyms: (json['antonyms'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      interviewExample: json['interview_example'] as String,
      examExample: json['exam_example'] as String,
      dailyLifeExample: json['daily_life_example'] as String,
      difficulty: json['difficulty'] as String? ?? 'Intermediate',
      sourceName: json['source_name'] as String? ?? 'Curated',
      isCompleted: json['is_completed'] as bool? ?? false,
      featuredDate: json['featured_date'] as String?,
    );
  }
}

class DailyWordPayload {
  const DailyWordPayload({
    required this.word,
    required this.completedToday,
    required this.dailyTarget,
    required this.currentStreak,
    required this.longestStreak,
    required this.examTrack,
  });

  final WordModel word;
  final int completedToday;
  final int dailyTarget;
  final int currentStreak;
  final int longestStreak;
  final String examTrack;

  DailyWordPayload copyWith({
    WordModel? word,
    int? completedToday,
    int? dailyTarget,
    int? currentStreak,
    int? longestStreak,
    String? examTrack,
  }) {
    return DailyWordPayload(
      word: word ?? this.word,
      completedToday: completedToday ?? this.completedToday,
      dailyTarget: dailyTarget ?? this.dailyTarget,
      currentStreak: currentStreak ?? this.currentStreak,
      longestStreak: longestStreak ?? this.longestStreak,
      examTrack: examTrack ?? this.examTrack,
    );
  }

  factory DailyWordPayload.fromJson(Map<String, dynamic> json) {
    return DailyWordPayload(
      word: WordModel.fromJson(json['word'] as Map<String, dynamic>),
      completedToday: json['completed_today'] as int? ?? 0,
      dailyTarget: json['daily_target'] as int? ?? 1,
      currentStreak: json['current_streak'] as int? ?? 0,
      longestStreak: json['longest_streak'] as int? ?? 0,
      examTrack: json['exam_track'] as String? ?? 'Interview & Exam',
    );
  }
}
