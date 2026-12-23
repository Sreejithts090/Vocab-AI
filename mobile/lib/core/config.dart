import 'dart:io' show Platform;

import 'package:flutter/foundation.dart' show kIsWeb;

class AppConfig {
  AppConfig._();

  static const String _envBaseUrl = String.fromEnvironment('API_BASE_URL');

  /// Override at build/run time with:
  /// `flutter run --dart-define=API_BASE_URL=https://api.example.com`
  static String get apiBaseUrl {
    if (_envBaseUrl.isNotEmpty) {
      return _envBaseUrl.replaceAll(RegExp(r'/$'), '');
    }
    if (kIsWeb) {
      return 'http://127.0.0.1:8000';
    }
    if (Platform.isAndroid) {
      // Android emulator loopback alias for host machine
      return 'http://10.0.2.2:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  static const List<String> examTracks = [
    'Interview & Exam',
    'Tech Interviews',
    'GRE',
    'IELTS',
    'TOEFL',
    'CAT',
    'UPSC',
    'General',
  ];
}
