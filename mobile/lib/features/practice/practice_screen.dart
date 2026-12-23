import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../models/vocab_models.dart';
import '../home/home_controller.dart';

class PracticeScreen extends ConsumerWidget {
  const PracticeScreen({
    super.key,
    required this.selectedWord,
    required this.onSelectWord,
    required this.onAskTutor,
  });

  final WordModel? selectedWord;
  final ValueChanged<WordModel> onSelectWord;
  final ValueChanged<WordModel> onAskTutor;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final homeState = ref.watch(homeControllerProvider);
    final word = selectedWord ?? homeState.daily?.word;
    final words = homeState.words;
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;

    if (word == null) {
      return const Scaffold(
        body: Center(
          child: Text('Load your daily word first to start practicing.'),
        ),
      );
    }

    final liveWord = words.firstWhere(
      (w) => w.id == word.id,
      orElse: () => word,
    );

    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: const Text(
            'Contextual Practice',
            style: TextStyle(fontWeight: FontWeight.w800),
          ),
          bottom: const TabBar(
            tabs: [
              Tab(icon: Icon(Icons.work_outline_rounded), text: 'Interview'),
              Tab(icon: Icon(Icons.school_outlined), text: 'Exam'),
              Tab(icon: Icon(Icons.coffee_outlined), text: 'Daily Life'),
            ],
          ),
        ),
        body: Column(
          children: [
            Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
              color: colorScheme.surfaceContainerLow,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          liveWord.word,
                          style: theme.textTheme.headlineSmall?.copyWith(
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                      if (words.length > 1)
                        PopupMenuButton<WordModel>(
                          tooltip: 'Switch word',
                          onSelected: onSelectWord,
                          itemBuilder: (context) => words
                              .map(
                                (w) => PopupMenuItem(
                                  value: w,
                                  child: Text(w.word),
                                ),
                              )
                              .toList(),
                          child: Chip(
                            avatar: const Icon(Icons.swap_horiz_rounded, size: 16),
                            label: const Text('Switch'),
                          ),
                        ),
                    ],
                  ),
                  Text(
                    liveWord.definition,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: TabBarView(
                children: [
                  _ContextUsagePane(
                    icon: Icons.work_outline_rounded,
                    title: 'Interview Usage',
                    example: liveWord.interviewExample,
                    tip:
                        'Say one STAR-method sentence aloud using "${liveWord.word.toLowerCase()}" to highlight decision-making or impact.',
                    synonyms: liveWord.synonyms,
                    antonyms: liveWord.antonyms,
                  ),
                  _ContextUsagePane(
                    icon: Icons.school_outlined,
                    title: 'Competitive Exam Usage',
                    example: liveWord.examExample,
                    tip:
                        'Notice tone and polarity. GRE/IELTS/CAT/UPSC questions often pair "${liveWord.word.toLowerCase()}" against its antonyms.',
                    synonyms: liveWord.synonyms,
                    antonyms: liveWord.antonyms,
                  ),
                  _ContextUsagePane(
                    icon: Icons.coffee_outlined,
                    title: 'Daily Life Usage',
                    example: liveWord.dailyLifeExample,
                    tip:
                        'Use "${liveWord.word.toLowerCase()}" in a quick text message or journal sentence today to lock it into active recall.',
                    synonyms: liveWord.synonyms,
                    antonyms: liveWord.antonyms,
                  ),
                ],
              ),
            ),
            SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                child: Row(
                  children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () => onAskTutor(liveWord),
                        icon: const Icon(Icons.auto_awesome_rounded),
                        label: const Text('Explain Nuance'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: FilledButton.icon(
                        onPressed: liveWord.isCompleted
                            ? null
                            : () async {
                                final msg = await ref
                                    .read(homeControllerProvider.notifier)
                                    .completeWord(liveWord.id);
                                if (msg != null && context.mounted) {
                                  ScaffoldMessenger.of(context).showSnackBar(
                                    SnackBar(content: Text(msg)),
                                  );
                                }
                              },
                        icon: Icon(
                          liveWord.isCompleted
                              ? Icons.check_circle_rounded
                              : Icons.done_all_rounded,
                        ),
                        label: Text(
                          liveWord.isCompleted ? 'Completed' : 'Mark Learned',
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ContextUsagePane extends StatelessWidget {
  const _ContextUsagePane({
    required this.icon,
    required this.title,
    required this.example,
    required this.tip,
    required this.synonyms,
    required this.antonyms,
  });

  final IconData icon;
  final String title;
  final String example;
  final String tip;
  final List<String> synonyms;
  final List<String> antonyms;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          elevation: 0,
          color: colorScheme.primaryContainer.withValues(alpha: 0.4),
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Icon(icon, color: colorScheme.primary),
                    const SizedBox(width: 8),
                    Text(
                      title,
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  '“$example”',
                  style: theme.textTheme.bodyLarge?.copyWith(
                    height: 1.5,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.lightbulb_outline_rounded, color: colorScheme.tertiary),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Active Recall Tip',
                        style: theme.textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(tip, style: theme.textTheme.bodyMedium),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        if (synonyms.isNotEmpty) ...[
          const SizedBox(height: 16),
          Text(
            'Synonyms',
            style: theme.textTheme.titleSmall?.copyWith(
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: synonyms.map((s) => Chip(label: Text(s))).toList(),
          ),
        ],
        if (antonyms.isNotEmpty) ...[
          const SizedBox(height: 16),
          Text(
            'Antonyms',
            style: theme.textTheme.titleSmall?.copyWith(
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: antonyms.map((a) => Chip(label: Text(a))).toList(),
          ),
        ],
      ],
    );
  }
}
