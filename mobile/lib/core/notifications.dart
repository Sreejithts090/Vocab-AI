import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

@pragma('vm:entry-point')
Future<void> _firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  // Background FCM hook; Firebase is already initialized when configured.
  if (kDebugMode) {
    debugPrint('FCM background message: ${message.messageId}');
  }
}

class NotificationService {
  NotificationService();

  final FlutterLocalNotificationsPlugin _localNotifications =
      FlutterLocalNotificationsPlugin();

  bool _initialized = false;
  bool _fcmAvailable = false;

  static const int _dailyReminderId = 1001;
  static const String _channelId = 'vocab_ai_daily_reminders';
  static const String _channelName = 'Daily Vocabulary Reminders';

  Future<void> initialize() async {
    if (_initialized) return;

    tz_data.initializeTimeZones();

    const androidSettings =
        AndroidInitializationSettings('@mipmap/ic_launcher');
    const iosSettings = DarwinInitializationSettings(
      requestAlertPermission: true,
      requestBadgePermission: true,
      requestSoundPermission: true,
    );

    const initSettings = InitializationSettings(
      android: androidSettings,
      iOS: iosSettings,
    );

    try {
      await _localNotifications.initialize(initSettings);
    } catch (e) {
      if (kDebugMode) {
        debugPrint('Local notifications unavailable on this platform: $e');
      }
    }

    // Initialize Firebase Cloud Messaging gracefully if native config files exist.
    try {
      await Firebase.initializeApp();
      FirebaseMessaging.onBackgroundMessage(
        _firebaseMessagingBackgroundHandler,
      );
      _fcmAvailable = true;

      FirebaseMessaging.onMessage.listen((RemoteMessage message) {
        final notification = message.notification;
        if (notification != null) {
          showInstantNotification(
            title: notification.title ?? 'Vocab AI',
            body: notification.body ?? 'Your daily vocabulary word is ready!',
          );
        }
      });
    } catch (e) {
      _fcmAvailable = false;
      if (kDebugMode) {
        debugPrint('FCM skipped (add Firebase config to enable push): $e');
      }
    }

    _initialized = true;
  }

  Future<void> requestPermissions() async {
    try {
      final androidPlugin = _localNotifications
          .resolvePlatformSpecificImplementation<
              AndroidFlutterLocalNotificationsPlugin>();
      await androidPlugin?.requestNotificationsPermission();
    } catch (_) {
      // Ignore on unsupported platforms
    }

    if (_fcmAvailable) {
      await FirebaseMessaging.instance.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );
    }
  }

  Future<String?> fetchFcmToken({
    required void Function(String token) onTokenRefresh,
  }) async {
    if (!_fcmAvailable) return null;
    try {
      FirebaseMessaging.instance.onTokenRefresh.listen(onTokenRefresh);
      return await FirebaseMessaging.instance.getToken();
    } catch (_) {
      return null;
    }
  }

  Future<void> showInstantNotification({
    required String title,
    required String body,
  }) async {
    const details = NotificationDetails(
      android: AndroidNotificationDetails(
        _channelId,
        _channelName,
        channelDescription: 'Daily word and streak reminders from Vocab AI',
        importance: Importance.high,
        priority: Priority.high,
      ),
      iOS: DarwinNotificationDetails(),
    );

    await _localNotifications.show(
      DateTime.now().millisecondsSinceEpoch ~/ 1000,
      title,
      body,
      details,
    );
  }

  Future<void> scheduleDailyReminder({
    required String timeHHMM,
    required bool enabled,
  }) async {
    try {
      await _localNotifications.cancel(_dailyReminderId);
      if (!enabled) return;

      final parts = timeHHMM.split(':');
      if (parts.length != 2) return;
      final hour = int.tryParse(parts[0]) ?? 8;
      final minute = int.tryParse(parts[1]) ?? 30;

      final now = tz.TZDateTime.now(tz.local);
      var scheduled = tz.TZDateTime(
        tz.local,
        now.year,
        now.month,
        now.day,
        hour,
        minute,
      );
      if (scheduled.isBefore(now)) {
        scheduled = scheduled.add(const Duration(days: 1));
      }

      const details = NotificationDetails(
        android: AndroidNotificationDetails(
          _channelId,
          _channelName,
          channelDescription: 'Daily word and streak reminders from Vocab AI',
          importance: Importance.high,
          priority: Priority.high,
        ),
        iOS: DarwinNotificationDetails(),
      );

      await _localNotifications.zonedSchedule(
        _dailyReminderId,
        'Time for your daily word',
        'Keep your streak alive — practice today\'s interview & exam word.',
        scheduled,
        details,
        androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        matchDateTimeComponents: DateTimeComponents.time,
        uiLocalNotificationDateInterpretation:
            UILocalNotificationDateInterpretation.absoluteTime,
      );
    } catch (e) {
      if (kDebugMode) {
        debugPrint('Could not schedule reminder: $e');
      }
    }
  }
}

final notificationServiceProvider = Provider<NotificationService>(
  (ref) => NotificationService(),
);
