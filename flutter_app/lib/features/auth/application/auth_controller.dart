import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../notifications/data/push_notification_service.dart';
import '../data/auth_models.dart';
import '../data/auth_repository.dart';

final authControllerProvider = NotifierProvider<AuthController, AuthState>(
  AuthController.new,
);

enum AuthStatus { restoring, unauthenticated, authenticated }

String roleHomePath(String role) {
  switch (role) {
    case 'CHARITY':
      return '/charity/dashboard';
    case 'SUPERADMIN':
    case 'VERIFICATION_OFFICER':
      return '/superadmin/dashboard';
    default:
      return '/user/dashboard';
  }
}

class AuthState {
  const AuthState({
    required this.status,
    this.user,
    this.error,
    this.isSubmitting = false,
    this.isRestoring = false,
  });

  const AuthState.unauthenticated({String? error})
    : this(status: AuthStatus.unauthenticated, error: error);

  final AuthStatus status;
  final AuthUser? user;
  final String? error;
  final bool isSubmitting;
  final bool isRestoring;
}

class AuthController extends Notifier<AuthState> {
  late AuthRepository _repository;

  @override
  AuthState build() {
    _repository = ref.watch(authRepositoryProvider);
    return const AuthState.unauthenticated();
  }

  Future<bool> login({required String login, required String password}) async {
    state = const AuthState(
      status: AuthStatus.unauthenticated,
      isSubmitting: true,
    );

    try {
      final user = await _repository.login(login: login, password: password);
      state = AuthState(status: AuthStatus.authenticated, user: user);
      return true;
    } on AuthFailure catch (error) {
      state = AuthState.unauthenticated(error: error.message);
      return false;
    } catch (_) {
      state = const AuthState.unauthenticated(
        error: 'Login failed. Please try again.',
      );
      return false;
    }
  }

  Future<void> restoreSession() async {
    if (state.status == AuthStatus.authenticated || state.isRestoring) return;

    state = const AuthState(status: AuthStatus.restoring, isRestoring: true);

    final user = await _repository.restoreSession();
    if (user == null) {
      state = const AuthState.unauthenticated();
      return;
    }

    state = AuthState(status: AuthStatus.authenticated, user: user);
  }

  void setUser(AuthUser user) {
    state = AuthState(status: AuthStatus.authenticated, user: user);
  }

  Future<void> logout() async {
    await ref.read(pushNotificationServiceProvider).unregister();
    await _repository.logout();
    state = const AuthState.unauthenticated();
  }
}
