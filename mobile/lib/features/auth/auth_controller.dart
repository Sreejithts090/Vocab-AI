import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api_client.dart';
import '../../core/notifications.dart';
import '../../core/secure_store.dart';
import '../../models/auth_models.dart';

enum AuthStatus { checking, authenticated, unauthenticated }

class AuthState {
  const AuthState({
    required this.status,
    this.user,
    this.isSubmitting = false,
    this.errorMessage,
  });

  final AuthStatus status;
  final UserModel? user;
  final bool isSubmitting;
  final String? errorMessage;

  AuthState copyWith({
    AuthStatus? status,
    UserModel? user,
    bool clearUser = false,
    bool? isSubmitting,
    String? errorMessage,
    bool clearError = false,
  }) {
    return AuthState(
      status: status ?? this.status,
      user: clearUser ? null : (user ?? this.user),
      isSubmitting: isSubmitting ?? this.isSubmitting,
      errorMessage: clearError ? null : (errorMessage ?? this.errorMessage),
    );
  }
}

class AuthController extends StateNotifier<AuthState> {
  AuthController(this._ref)
      : super(const AuthState(status: AuthStatus.checking)) {
    _listenForSessionExpiry();
    restoreSession();
  }

  final Ref _ref;

  void _listenForSessionExpiry() {
    _ref.listen<int>(sessionExpiredProvider, (prev, next) {
      if (next != prev && state.status == AuthStatus.authenticated) {
        state = const AuthState(
          status: AuthStatus.unauthenticated,
          errorMessage: 'Your session expired. Please sign in again.',
        );
      }
    });
  }

  Future<void> restoreSession() async {
    final store = _ref.read(secureStoreProvider);
    final hasTokens = await store.hasTokens();
    if (!hasTokens) {
      state = const AuthState(status: AuthStatus.unauthenticated);
      return;
    }

    try {
      final api = _ref.read(apiClientProvider).dio;
      final res = await api.get<Map<String, dynamic>>('/auth/me');
      final user = UserModel.fromJson(res.data!);
      state = AuthState(status: AuthStatus.authenticated, user: user);
      await _syncFcmToken();
    } catch (_) {
      await store.clearSession();
      state = const AuthState(status: AuthStatus.unauthenticated);
    }
  }

  Future<bool> login({
    required String email,
    required String password,
  }) async {
    state = state.copyWith(isSubmitting: true, clearError: true);
    try {
      final api = _ref.read(apiClientProvider).dio;
      final res = await api.post<Map<String, dynamic>>(
        '/auth/login',
        data: {'email': email.trim(), 'password': password},
      );
      final session = AuthSession.fromJson(res.data!);
      await _ref.read(secureStoreProvider).saveSession(
            accessToken: session.accessToken,
            refreshToken: session.refreshToken,
            email: session.user.email,
            fullName: session.user.fullName,
          );
      state = AuthState(status: AuthStatus.authenticated, user: session.user);
      await _syncFcmToken();
      return true;
    } catch (e) {
      state = state.copyWith(
        isSubmitting: false,
        errorMessage: extractApiError(e),
      );
      return false;
    }
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String password,
  }) async {
    state = state.copyWith(isSubmitting: true, clearError: true);
    try {
      final api = _ref.read(apiClientProvider).dio;
      final res = await api.post<Map<String, dynamic>>(
        '/auth/register',
        data: {
          'full_name': fullName.trim(),
          'email': email.trim(),
          'password': password,
        },
      );
      final session = AuthSession.fromJson(res.data!);
      await _ref.read(secureStoreProvider).saveSession(
            accessToken: session.accessToken,
            refreshToken: session.refreshToken,
            email: session.user.email,
            fullName: session.user.fullName,
          );
      state = AuthState(status: AuthStatus.authenticated, user: session.user);
      await _syncFcmToken();
      return true;
    } catch (e) {
      state = state.copyWith(
        isSubmitting: false,
        errorMessage: extractApiError(e),
      );
      return false;
    }
  }

  Future<void> logout() async {
    final store = _ref.read(secureStoreProvider);
    final refreshToken = await store.getRefreshToken();
    try {
      final api = _ref.read(apiClientProvider).dio;
      await api.post<Map<String, dynamic>>(
        '/auth/logout',
        data: {'refresh_token': refreshToken},
      );
    } catch (_) {
      // Clear local session regardless of network errors during logout.
    } finally {
      await store.clearSession();
      state = const AuthState(status: AuthStatus.unauthenticated);
    }
  }

  Future<void> _syncFcmToken() async {
    final notifications = _ref.read(notificationServiceProvider);
    await notifications.requestPermissions();
    final token = await notifications.fetchFcmToken(
      onTokenRefresh: _sendFcmTokenToServer,
    );
    if (token != null && token.isNotEmpty) {
      await _sendFcmTokenToServer(token);
    }
  }

  Future<void> _sendFcmTokenToServer(String token) async {
    try {
      final api = _ref.read(apiClientProvider).dio;
      await api.put<Map<String, dynamic>>(
        '/auth/fcm-token',
        data: {'fcm_token': token},
      );
    } catch (_) {
      // Non-blocking sync failure
    }
  }
}

final authControllerProvider =
    StateNotifierProvider<AuthController, AuthState>(
  (ref) => AuthController(ref),
);
