import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class SecureStore {
  SecureStore()
      : _storage = const FlutterSecureStorage(
          aOptions: AndroidOptions(encryptedSharedPreferences: true),
          iOptions: IOSOptions(
            accessibility: KeychainAccessibility.first_unlock,
          ),
        );

  final FlutterSecureStorage _storage;
  static final Map<String, String> _webCache = {};

  static const _accessTokenKey = 'vocab_ai_access_token';
  static const _refreshTokenKey = 'vocab_ai_refresh_token';
  static const _userEmailKey = 'vocab_ai_user_email';
  static const _userNameKey = 'vocab_ai_user_name';

  Future<void> saveSession({
    required String accessToken,
    required String refreshToken,
    String? email,
    String? fullName,
  }) async {
    if (kIsWeb) {
      _webCache[_accessTokenKey] = accessToken;
      _webCache[_refreshTokenKey] = refreshToken;
      if (email != null) _webCache[_userEmailKey] = email;
      if (fullName != null) _webCache[_userNameKey] = fullName;
      return;
    }

    await Future.wait([
      _storage.write(key: _accessTokenKey, value: accessToken),
      _storage.write(key: _refreshTokenKey, value: refreshToken),
      if (email != null) _storage.write(key: _userEmailKey, value: email),
      if (fullName != null) _storage.write(key: _userNameKey, value: fullName),
    ]);
  }

  Future<String?> getAccessToken() async {
    if (kIsWeb) return _webCache[_accessTokenKey];
    return _storage.read(key: _accessTokenKey);
  }

  Future<String?> getRefreshToken() async {
    if (kIsWeb) return _webCache[_refreshTokenKey];
    return _storage.read(key: _refreshTokenKey);
  }

  Future<String?> getUserEmail() async {
    if (kIsWeb) return _webCache[_userEmailKey];
    return _storage.read(key: _userEmailKey);
  }

  Future<String?> getUserName() async {
    if (kIsWeb) return _webCache[_userNameKey];
    return _storage.read(key: _userNameKey);
  }

  Future<bool> hasTokens() async {
    final access = await getAccessToken();
    final refresh = await getRefreshToken();
    return (access != null && access.isNotEmpty) &&
        (refresh != null && refresh.isNotEmpty);
  }

  Future<void> clearSession() async {
    if (kIsWeb) {
      _webCache.clear();
      return;
    }

    await Future.wait([
      _storage.delete(key: _accessTokenKey),
      _storage.delete(key: _refreshTokenKey),
      _storage.delete(key: _userEmailKey),
      _storage.delete(key: _userNameKey),
    ]);
  }
}

final secureStoreProvider = Provider<SecureStore>((ref) => SecureStore());