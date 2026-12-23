import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'config.dart';
import 'secure_store.dart';

/// Broadcasts session expiration when a refresh token fails or is revoked.
final sessionExpiredProvider = StateProvider<int>((ref) => 0);

class ApiClient {
  ApiClient({
    required SecureStore secureStore,
    required void Function() onSessionExpired,
  })  : _secureStore = secureStore,
        _onSessionExpired = onSessionExpired,
        dio = Dio(
          BaseOptions(
            baseUrl: AppConfig.apiBaseUrl,
            connectTimeout: const Duration(seconds: 12),
            receiveTimeout: const Duration(seconds: 30),
            sendTimeout: const Duration(seconds: 15),
            headers: const {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
          ),
        ),
        _refreshDio = Dio(
          BaseOptions(
            baseUrl: AppConfig.apiBaseUrl,
            connectTimeout: const Duration(seconds: 12),
            receiveTimeout: const Duration(seconds: 15),
            headers: const {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
          ),
        ) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final isAuthEntry = options.path == '/auth/login' ||
              options.path == '/auth/register' ||
              options.path == '/auth/refresh';
          if (!isAuthEntry) {
            final token = await _secureStore.getAccessToken();
            if (token != null && token.isNotEmpty) {
              options.headers['Authorization'] = 'Bearer $token';
            }
          }
          handler.next(options);
        },
        onError: (err, handler) async {
          final statusCode = err.response?.statusCode;
          final requestOptions = err.requestOptions;
          final alreadyRetried = requestOptions.extra['retried'] == true;
          final isAuthEndpoint = requestOptions.path.startsWith('/auth/login') ||
              requestOptions.path.startsWith('/auth/register') ||
              requestOptions.path.startsWith('/auth/refresh') ||
              requestOptions.path.startsWith('/auth/logout');

          if (statusCode != 401 || alreadyRetried || isAuthEndpoint) {
            handler.next(err);
            return;
          }

          final refreshed = await _refreshTokensSynchronized();
          if (!refreshed) {
            await _secureStore.clearSession();
            _onSessionExpired();
            handler.next(err);
            return;
          }

          try {
            final newAccessToken = await _secureStore.getAccessToken();
            final retryOptions = requestOptions
              ..extra['retried'] = true
              ..headers['Authorization'] = 'Bearer $newAccessToken';
            final response = await dio.fetch(retryOptions);
            handler.resolve(response);
          } on DioException catch (retryError) {
            handler.next(retryError);
          }
        },
      ),
    );
  }

  final Dio dio;
  final Dio _refreshDio;
  final SecureStore _secureStore;
  final void Function() _onSessionExpired;
  Completer<bool>? _refreshCompleter;

  /// Ensures concurrent 401 responses share a single token rotation request.
  Future<bool> _refreshTokensSynchronized() async {
    if (_refreshCompleter != null) {
      return _refreshCompleter!.future;
    }

    final completer = Completer<bool>();
    _refreshCompleter = completer;

    try {
      final refreshToken = await _secureStore.getRefreshToken();
      if (refreshToken == null || refreshToken.isEmpty) {
        completer.complete(false);
        return false;
      }

      final response = await _refreshDio.post<Map<String, dynamic>>(
        '/auth/refresh',
        data: {'refresh_token': refreshToken},
      );

      final data = response.data;
      if (data == null ||
          data['access_token'] == null ||
          data['refresh_token'] == null) {
        completer.complete(false);
        return false;
      }

      final user = data['user'] as Map<String, dynamic>?;
      await _secureStore.saveSession(
        accessToken: data['access_token'] as String,
        refreshToken: data['refresh_token'] as String,
        email: user?['email'] as String?,
        fullName: user?['full_name'] as String?,
      );
      completer.complete(true);
      return true;
    } on DioException {
      completer.complete(false);
      return false;
    } catch (_) {
      completer.complete(false);
      return false;
    } finally {
      _refreshCompleter = null;
    }
  }
}

/// Extract a readable backend error message from a DioException.
String extractApiError(Object error) {
  if (error is DioException) {
    final data = error.response?.data;
    if (data is Map<String, dynamic>) {
      final detail = data['detail'];
      if (detail is String && detail.isNotEmpty) {
        return detail;
      }
      if (detail is List && detail.isNotEmpty) {
        final first = detail.first;
        if (first is Map && first['msg'] is String) {
          return first['msg'] as String;
        }
      }
    }
    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.receiveTimeout) {
      return 'Request timed out. Check your connection and try again.';
    }
    if (error.type == DioExceptionType.connectionError) {
      return 'Unable to reach the server at ${AppConfig.apiBaseUrl}.';
    }
  }
  return 'Something went wrong. Please try again.';
}

final apiClientProvider = Provider<ApiClient>((ref) {
  final secureStore = ref.watch(secureStoreProvider);
  return ApiClient(
    secureStore: secureStore,
    onSessionExpired: () {
      ref.read(sessionExpiredProvider.notifier).state++;
    },
  );
});
