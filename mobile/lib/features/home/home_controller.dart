import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api_client.dart';
import '../../core/notifications.dart';
import '../../models/goal_models.dart';
import '../../models/vocab_models.dart';

class HomeState {
  const HomeState({
    this.isLoading = true,
    this.daily,
    this.goal,
    this.words = const [],
    this.errorMessage,
    this.isCompleting = false,
  });

  final bool isLoading;
  final DailyWordPayload? daily;
  final LearningGoalModel? goal;
  final List<WordModel> words;
  final String? errorMessage;
  final bool isCompleting;

  HomeState copyWith({
    bool? isLoading,
    DailyWordPayload? daily,
    LearningGoalModel? goal,
    List<WordModel>? words,
    String? errorMessage,
    bool clearError = false,
    bool? isCompleting,
  }) {
    return HomeState(
      isLoading: isLoading ?? this.isLoading,
      daily: daily ?? this.daily,
      goal: goal ?? this.goal,
      words: words ?? this.words,
      errorMessage: clearError ? null : (errorMessage ?? this.errorMessage),
      isCompleting: isCompleting ?? this.isCompleting,
    );
  }
}

class HomeController extends StateNotifier<HomeState> {
  HomeController(this._ref) : super(const HomeState()) {
    loadDashboard();
  }

  final Ref _ref;

  Future<void> loadDashboard() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final api = _ref.read(apiClientProvider).dio;
      final results = await Future.wait([
        api.get<Map<String, dynamic>>('/vocab/daily'),
        api.get<Map<String, dynamic>>('/goals'),
        api.get<Map<String, dynamic>>('/vocab/words', queryParameters: {
          'page': 1,
          'page_size': 30,
        }),
      ]);

      final daily = DailyWordPayload.fromJson(results[0].data!);
      final goal = LearningGoalModel.fromJson(results[1].data!);
      final wordItems = (results[2].data!['items'] as List<dynamic>? ?? [])
          .map((item) => WordModel.fromJson(item as Map<String, dynamic>))
          .toList();

      await _ref.read(notificationServiceProvider).scheduleDailyReminder(
            timeHHMM: goal.reminderTime,
            enabled: goal.notificationsEnabled,
          );

      state = HomeState(
        isLoading: false,
        daily: daily,
        goal: goal,
        words: wordItems,
      );
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        errorMessage: extractApiError(e),
      );
    }
  }

  Future<String?> completeWord(String wordId) async {
    state = state.copyWith(isCompleting: true, clearError: true);
    try {
      final api = _ref.read(apiClientProvider).dio;
      final res = await api.post<Map<String, dynamic>>(
        '/vocab/$wordId/complete',
      );
      final data = res.data!;
      final completedToday = data['completed_today'] as int? ?? 0;
      final dailyTarget = data['daily_target'] as int? ?? 1;
      final currentStreak = data['current_streak'] as int? ?? 0;
      final longestStreak = data['longest_streak'] as int? ?? 0;

      final updatedWords = state.words
          .map((w) => w.id == wordId ? w.copyWith(isCompleted: true) : w)
          .toList();

      DailyWordPayload? updatedDaily = state.daily;
      if (updatedDaily != null) {
        updatedDaily = updatedDaily.copyWith(
          word: updatedDaily.word.id == wordId
              ? updatedDaily.word.copyWith(isCompleted: true)
              : updatedDaily.word,
          completedToday: completedToday,
          dailyTarget: dailyTarget,
          currentStreak: currentStreak,
          longestStreak: longestStreak,
        );
      }

      state = state.copyWith(
        isCompleting: false,
        daily: updatedDaily,
        words: updatedWords,
      );
      return data['already_completed'] == true
          ? 'Already marked as learned!'
          : 'Great job! Streak updated to $currentStreak day${currentStreak == 1 ? '' : 's'}.';
    } catch (e) {
      state = state.copyWith(
        isCompleting: false,
        errorMessage: extractApiError(e),
      );
      return null;
    }
  }

  Future<bool> updateGoals({
    required int dailyTarget,
    required String examTrack,
    required String reminderTime,
    required bool notificationsEnabled,
  }) async {
    try {
      final api = _ref.read(apiClientProvider).dio;
      final res = await api.put<Map<String, dynamic>>(
        '/goals',
        data: {
          'daily_target': dailyTarget,
          'exam_track': examTrack,
          'reminder_time': reminderTime,
          'notifications_enabled': notificationsEnabled,
        },
      );
      final updatedGoal = LearningGoalModel.fromJson(res.data!);

      await _ref.read(notificationServiceProvider).scheduleDailyReminder(
            timeHHMM: updatedGoal.reminderTime,
            enabled: updatedGoal.notificationsEnabled,
          );

      state = state.copyWith(
        goal: updatedGoal,
        daily: state.daily?.copyWith(
          dailyTarget: updatedGoal.dailyTarget,
          examTrack: updatedGoal.examTrack,
          completedToday: updatedGoal.completedToday,
          currentStreak: updatedGoal.currentStreak,
          longestStreak: updatedGoal.longestStreak,
        ),
      );
      return true;
    } catch (e) {
      state = state.copyWith(errorMessage: extractApiError(e));
      return false;
    }
  }
}

final homeControllerProvider =
    StateNotifierProvider<HomeController, HomeState>(
  (ref) => HomeController(ref),
);
