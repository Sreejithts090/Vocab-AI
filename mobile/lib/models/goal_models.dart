class LearningGoalModel {
  const LearningGoalModel({
    required this.id,
    required this.dailyTarget,
    required this.examTrack,
    required this.reminderTime,
    required this.timezone,
    required this.notificationsEnabled,
    required this.currentStreak,
    required this.longestStreak,
    required this.completedToday,
  });

  final String id;
  final int dailyTarget;
  final String examTrack;
  final String reminderTime;
  final String timezone;
  final bool notificationsEnabled;
  final int currentStreak;
  final int longestStreak;
  final int completedToday;

  factory LearningGoalModel.fromJson(Map<String, dynamic> json) {
    return LearningGoalModel(
      id: json['id'] as String,
      dailyTarget: json['daily_target'] as int? ?? 1,
      examTrack: json['exam_track'] as String? ?? 'Interview & Exam',
      reminderTime: json['reminder_time'] as String? ?? '08:30',
      timezone: json['timezone'] as String? ?? 'UTC',
      notificationsEnabled: json['notifications_enabled'] as bool? ?? true,
      currentStreak: json['current_streak'] as int? ?? 0,
      longestStreak: json['longest_streak'] as int? ?? 0,
      completedToday: json['completed_today'] as int? ?? 0,
    );
  }
}
