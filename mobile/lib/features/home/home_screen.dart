import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/config.dart';
import '../../models/goal_models.dart';
import '../../models/vocab_models.dart';
import '../auth/auth_controller.dart';
import 'home_controller.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({
    super.key,
    required this.onPracticeWord,
    required this.onAskTutor,
  });

  final void Function(WordModel word) onPracticeWord;
  final void Function(WordModel word) onAskTutor;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(homeControllerProvider);
    final user = ref.watch(authControllerProvider).user;
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Vocab AI',
              style: theme.textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.w800,
              ),
            ),
            if (user != null)
              Text(
                'Welcome back, ${user.fullName.split(' ').first}',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colorScheme.onSurfaceVariant,
                ),
              ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Goal settings',
            icon: const Icon(Icons.tune_rounded),
            onPressed: state.goal == null
                ? null
                : () => _showGoalSheet(context, ref, state.goal!),
          ),
          IconButton(
            tooltip: 'Sign out',
            icon: const Icon(Icons.logout_rounded),
            onPressed: () => ref.read(authControllerProvider.notifier).logout(),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () =>
            ref.read(homeControllerProvider.notifier).loadDashboard(),
        child: _buildBody(context, ref, state),
      ),
    );
  }

  Widget _buildBody(BuildContext context, WidgetRef ref, HomeState state) {
    if (state.isLoading && state.daily == null) {
      return const Center(child: CircularProgressIndicator());
    }

    if (state.errorMessage != null && state.daily == null) {
      return ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const SizedBox(height: 60),
          Icon(
            Icons.cloud_off_rounded,
            size: 56,
            color: Theme.of(context).colorScheme.outline,
          ),
          const SizedBox(height: 16),
          Text(
            state.errorMessage!,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const SizedBox(height: 20),
          Center(
            child: FilledButton.icon(
              onPressed: () =>
                  ref.read(homeControllerProvider.notifier).loadDashboard(),
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Retry'),
            ),
          ),
        ],
      );
    }

    final daily = state.daily;
    if (daily == null) {
      return const Center(child: Text('No daily word found.'));
    }

    final word = daily.word;
    final progress = daily.dailyTarget > 0
        ? (daily.completedToday / daily.dailyTarget).clamp(0.0, 1.0)
        : 0.0;

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 28),
      children: [
        _StreakAndGoalCard(
          progress: progress,
          completedToday: daily.completedToday,
          dailyTarget: daily.dailyTarget,
          currentStreak: daily.currentStreak,
          longestStreak: daily.longestStreak,
          examTrack: daily.examTrack,
          onEditGoal: state.goal == null
              ? null
              : () => _showGoalSheet(context, ref, state.goal!),
        ),
        const SizedBox(height: 16),
        _DailyWordCard(
          word: word,
          isCompleting: state.isCompleting,
          onComplete: () async {
            final message = await ref
                .read(homeControllerProvider.notifier)
                .completeWord(word.id);
            if (message != null && context.mounted) {
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(content: Text(message)),
              );
            }
          },
          onPractice: () => onPracticeWord(word),
          onAskTutor: () => onAskTutor(word),
        ),
        const SizedBox(height: 20),
        Text(
          'Recent Words',
          style: Theme.of(context).textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
        ),
        const SizedBox(height: 10),
        ...state.words.take(6).map(
              (item) => Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  title: Row(
                    children: [
                      Text(
                        item.word,
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(width: 8),
                      if (item.partOfSpeech.isNotEmpty)
                        Text(
                          item.partOfSpeech,
                          style: TextStyle(
                            fontSize: 12,
                            color: Theme.of(context)
                                .colorScheme
                                .onSurfaceVariant,
                          ),
                        ),
                    ],
                  ),
                  subtitle: Text(
                    item.definition,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  trailing: item.isCompleted
                      ? Icon(
                          Icons.check_circle_rounded,
                          color: Theme.of(context).colorScheme.primary,
                        )
                      : const Icon(Icons.chevron_right_rounded),
                  onTap: () => onPracticeWord(item),
                ),
              ),
            ),
      ],
    );
  }

  void _showGoalSheet(
    BuildContext context,
    WidgetRef ref,
    LearningGoalModel goal,
  ) {
    int target = goal.dailyTarget;
    String track = goal.examTrack;
    String reminderTime = goal.reminderTime;
    bool enabled = goal.notificationsEnabled;

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (sheetContext, setSheetState) {
            return Padding(
              padding: EdgeInsets.fromLTRB(
                20,
                8,
                20,
                MediaQuery.of(sheetContext).viewInsets.bottom + 24,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Daily Learning Goals',
                    style: Theme.of(sheetContext).textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                  const SizedBox(height: 16),
                  Text('Daily target: $target word${target == 1 ? '' : 's'}'),
                  Slider(
                    value: target.toDouble(),
                    min: 1,
                    max: 10,
                    divisions: 9,
                    label: '$target',
                    onChanged: (value) =>
                        setSheetState(() => target = value.round()),
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    value: AppConfig.examTracks.contains(track)
                        ? track
                        : AppConfig.examTracks.first,
                    decoration: const InputDecoration(labelText: 'Exam track'),
                    items: AppConfig.examTracks
                        .map(
                          (item) => DropdownMenuItem(
                            value: item,
                            child: Text(item),
                          ),
                        )
                        .toList(),
                    onChanged: (value) {
                      if (value != null) setSheetState(() => track = value);
                    },
                  ),
                  const SizedBox(height: 12),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Daily reminder notification'),
                    subtitle: Text('Scheduled at $reminderTime'),
                    value: enabled,
                    onChanged: (value) =>
                        setSheetState(() => enabled = value),
                  ),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: OutlinedButton.icon(
                      onPressed: () async {
                        final parts = reminderTime.split(':');
                        final initial = TimeOfDay(
                          hour: int.tryParse(parts[0]) ?? 8,
                          minute: int.tryParse(parts[1]) ?? 30,
                        );
                        final picked = await showTimePicker(
                          context: sheetContext,
                          initialTime: initial,
                        );
                        if (picked != null) {
                          final hh = picked.hour.toString().padLeft(2, '0');
                          final mm = picked.minute.toString().padLeft(2, '0');
                          setSheetState(() => reminderTime = '$hh:$mm');
                        }
                      },
                      icon: const Icon(Icons.schedule_rounded),
                      label: Text('Change time ($reminderTime)'),
                    ),
                  ),
                  const SizedBox(height: 20),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton(
                      onPressed: () async {
                        final ok = await ref
                            .read(homeControllerProvider.notifier)
                            .updateGoals(
                              dailyTarget: target,
                              examTrack: track,
                              reminderTime: reminderTime,
                              notificationsEnabled: enabled,
                            );
                        if (sheetContext.mounted) {
                          Navigator.of(sheetContext).pop();
                          if (ok && context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Learning goals updated!'),
                              ),
                            );
                          }
                        }
                      },
                      child: const Text('Save Goal Settings'),
                    ),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }
}

class _StreakAndGoalCard extends StatelessWidget {
  const _StreakAndGoalCard({
    required this.progress,
    required this.completedToday,
    required this.dailyTarget,
    required this.currentStreak,
    required this.longestStreak,
    required this.examTrack,
    this.onEditGoal,
  });

  final double progress;
  final int completedToday;
  final int dailyTarget;
  final int currentStreak;
  final int longestStreak;
  final String examTrack;
  final VoidCallback? onEditGoal;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;

    return Card(
      elevation: 0,
      color: colorScheme.primaryContainer.withValues(alpha: 0.55),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            SizedBox(
              width: 82,
              height: 82,
              child: CustomPaint(
                painter: _GoalRingPainter(
                  progress: progress,
                  trackColor: colorScheme.outlineVariant,
                  progressColor: colorScheme.primary,
                ),
                child: Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        '$completedToday/$dailyTarget',
                        style: theme.textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      Text(
                        'today',
                        style: theme.textTheme.labelSmall?.copyWith(
                          color: colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(width: 18),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(
                        Icons.local_fire_department_rounded,
                        color: Colors.deepOrange,
                        size: 20,
                      ),
                      const SizedBox(width: 4),
                      Text(
                        '$currentStreak day streak',
                        style: theme.textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Best: $longestStreak days',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: colorScheme.onSurfaceVariant,
                    ),
                  ),
                  const SizedBox(height: 8),
                  ActionChip(
                    avatar: const Icon(Icons.flag_outlined, size: 16),
                    label: Text(examTrack),
                    onPressed: onEditGoal,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _GoalRingPainter extends CustomPainter {
  _GoalRingPainter({
    required this.progress,
    required this.trackColor,
    required this.progressColor,
  });

  final double progress;
  final Color trackColor;
  final Color progressColor;

  @override
  void paint(Canvas canvas, Size size) {
    const strokeWidth = 8.0;
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (math.min(size.width, size.height) - strokeWidth) / 2;

    final trackPaint = Paint()
      ..color = trackColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth;

    final progressPaint = Paint()
      ..color = progressColor
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeWidth = strokeWidth;

    canvas.drawCircle(center, radius, trackPaint);
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      -math.pi / 2,
      2 * math.pi * progress,
      false,
      progressPaint,
    );
  }

  @override
  bool shouldRepaint(covariant _GoalRingPainter oldDelegate) {
    return oldDelegate.progress != progress ||
        oldDelegate.progressColor != progressColor;
  }
}

class _DailyWordCard extends StatelessWidget {
  const _DailyWordCard({
    required this.word,
    required this.isCompleting,
    required this.onComplete,
    required this.onPractice,
    required this.onAskTutor,
  });

  final WordModel word;
  final bool isCompleting;
  final VoidCallback onComplete;
  final VoidCallback onPractice;
  final VoidCallback onAskTutor;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;

    return Card(
      elevation: 1,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Chip(
                  label: const Text('Word of the Day'),
                  backgroundColor: colorScheme.secondaryContainer,
                  side: BorderSide.none,
                  visualDensity: VisualDensity.compact,
                ),
                const Spacer(),
                Chip(
                  label: Text(word.difficulty),
                  visualDensity: VisualDensity.compact,
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              word.word,
              style: theme.textTheme.headlineMedium?.copyWith(
                fontWeight: FontWeight.w800,
                letterSpacing: -0.5,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              [
                if (word.pronunciation.isNotEmpty) '/${word.pronunciation}/',
                if (word.partOfSpeech.isNotEmpty) word.partOfSpeech,
              ].join(' • '),
              style: theme.textTheme.bodyMedium?.copyWith(
                color: colorScheme.primary,
                fontStyle: FontStyle.italic,
              ),
            ),
            const SizedBox(height: 14),
            Text(
              word.definition,
              style: theme.textTheme.bodyLarge?.copyWith(height: 1.45),
            ),
            if (word.synonyms.isNotEmpty) ...[
              const SizedBox(height: 14),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: word.synonyms
                    .map(
                      (s) => Chip(
                        label: Text(s),
                        visualDensity: VisualDensity.compact,
                      ),
                    )
                    .toList(),
              ),
            ],
            const SizedBox(height: 18),
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: word.isCompleted || isCompleting ? null : onComplete,
                icon: Icon(
                  word.isCompleted
                      ? Icons.check_circle_rounded
                      : Icons.task_alt_rounded,
                ),
                label: Text(
                  word.isCompleted ? 'Learned Today' : 'Mark as Learned',
                ),
              ),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: onPractice,
                    icon: const Icon(Icons.menu_book_rounded),
                    label: const Text('Practice'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: onAskTutor,
                    icon: const Icon(Icons.auto_awesome_rounded),
                    label: const Text('Ask Tutor'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
