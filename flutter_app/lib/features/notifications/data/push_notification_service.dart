import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'push_device_repository.dart';

final pushNotificationServiceProvider = Provider<PushNotificationService>((
  ref,
) {
  final service = PushNotificationService(
    ref.watch(pushDeviceRepositoryProvider),
  );
  ref.onDispose(service.dispose);
  return service;
});

enum PushSetupStatus { ready, permissionDenied, unavailable, failed }

class PushSetupResult {
  const PushSetupResult(this.status, {this.message});

  final PushSetupStatus status;
  final String? message;

  bool get isReady => status == PushSetupStatus.ready;
}

class PushNotificationService {
  PushNotificationService(this._repository);

  final PushDeviceRepository _repository;
  final _messageController = StreamController<RemoteMessage>.broadcast();
  StreamSubscription<String>? _tokenRefreshSubscription;
  StreamSubscription<RemoteMessage>? _foregroundSubscription;
  StreamSubscription<RemoteMessage>? _openedSubscription;
  String? _lastToken;
  String _locale = 'en';
  void Function(String target)? _onTarget;
  void Function(RemoteMessage message)? _onForegroundMessage;
  bool _started = false;

  Stream<RemoteMessage> get messages => _messageController.stream;

  Future<PushSetupResult> initialize({
    required String locale,
    required void Function(String target) onTarget,
    void Function(RemoteMessage message)? onForegroundMessage,
  }) async {
    _locale = locale;
    _onTarget = onTarget;
    _onForegroundMessage = onForegroundMessage;
    if (_started) {
      if (_lastToken != null) {
        await _registerToken(_lastToken!);
      }
      return const PushSetupResult(PushSetupStatus.ready);
    }

    final firebaseReady = await _initializeFirebase();
    if (!firebaseReady) {
      return const PushSetupResult(
        PushSetupStatus.unavailable,
        message: 'Firebase push configuration is not available for this build.',
      );
    }

    final messaging = FirebaseMessaging.instance;
    try {
      final permission = await messaging.requestPermission(
        alert: true,
        announcement: false,
        badge: true,
        carPlay: false,
        criticalAlert: false,
        provisional: true,
        sound: true,
      );
      if (permission.authorizationStatus == AuthorizationStatus.denied) {
        return const PushSetupResult(PushSetupStatus.permissionDenied);
      }

      final tokenCompleter = Completer<String?>();
      _tokenRefreshSubscription = messaging.onRegistered.listen((nextToken) {
        if (!tokenCompleter.isCompleted) tokenCompleter.complete(nextToken);
        unawaited(_registerToken(nextToken));
      });
      await _registerFirebaseMessaging(messaging);
      final token = await tokenCompleter.future.timeout(
        const Duration(seconds: 10),
        onTimeout: () => null,
      );
      if (token == null || token.isEmpty) {
        return const PushSetupResult(
          PushSetupStatus.failed,
          message: 'Firebase did not return a device token.',
        );
      }

      _lastToken = token;
      await _registerToken(token);
      _foregroundSubscription = FirebaseMessaging.onMessage.listen((message) {
        _messageController.add(message);
        _onForegroundMessage?.call(message);
      });
      _openedSubscription = FirebaseMessaging.onMessageOpenedApp.listen(
        _handleTarget,
      );
      final initialMessage = await messaging.getInitialMessage();
      if (initialMessage != null) _handleTarget(initialMessage);
      _started = true;
      return const PushSetupResult(PushSetupStatus.ready);
    } on FirebaseException catch (error) {
      return PushSetupResult(PushSetupStatus.failed, message: error.message);
    } catch (error) {
      return PushSetupResult(PushSetupStatus.failed, message: '$error');
    }
  }

  Future<void> updateLocale(String locale) async {
    _locale = locale;
    if (_lastToken != null) await _registerToken(_lastToken!);
  }

  Future<void> unregister() async {
    final token = _lastToken;
    if (token != null) {
      try {
        await _repository.unregister(token);
      } on PushDeviceFailure {
        // The local session is still cleared even when the remote cleanup fails.
      }
    }
    await _stopSubscriptions();
    _lastToken = null;
    _started = false;
    _onForegroundMessage = null;
  }

  Future<void> _registerToken(String token) async {
    _lastToken = token;
    try {
      await _repository.register(
        token: token,
        platform: _platform,
        locale: _locale,
      );
    } on PushDeviceFailure {
      // Token refresh will retry; push registration must not block sign-in.
    }
  }

  Future<void> _registerFirebaseMessaging(FirebaseMessaging messaging) {
    if (kIsWeb) {
      const vapidKey = String.fromEnvironment('FIREBASE_VAPID_KEY');
      return messaging.register(vapidKey: vapidKey);
    }
    return messaging.register();
  }

  Future<bool> _initializeFirebase() async {
    try {
      if (Firebase.apps.isNotEmpty) return true;
      if (kIsWeb) {
        final options = _webFirebaseOptions;
        if (options == null) return false;
        await Firebase.initializeApp(options: options);
      } else {
        await Firebase.initializeApp();
      }
      return true;
    } on FirebaseException catch (error) {
      debugPrint('Firebase initialization failed: ${error.message}');
      return false;
    } catch (error) {
      debugPrint('Firebase initialization failed: $error');
      return false;
    }
  }

  FirebaseOptions? get _webFirebaseOptions {
    const apiKey = String.fromEnvironment('FIREBASE_API_KEY');
    const appId = String.fromEnvironment('FIREBASE_APP_ID');
    const messagingSenderId = String.fromEnvironment(
      'FIREBASE_MESSAGING_SENDER_ID',
    );
    const projectId = String.fromEnvironment('FIREBASE_PROJECT_ID');
    if ([
      apiKey,
      appId,
      messagingSenderId,
      projectId,
    ].any((value) => value.isEmpty)) {
      return null;
    }
    return const FirebaseOptions(
      apiKey: apiKey,
      appId: appId,
      messagingSenderId: messagingSenderId,
      projectId: projectId,
      authDomain: String.fromEnvironment('FIREBASE_AUTH_DOMAIN'),
      storageBucket: String.fromEnvironment('FIREBASE_STORAGE_BUCKET'),
      measurementId: String.fromEnvironment('FIREBASE_MEASUREMENT_ID'),
    );
  }

  String get _platform {
    if (kIsWeb) return 'WEB';
    return switch (defaultTargetPlatform) {
      TargetPlatform.android => 'ANDROID',
      TargetPlatform.iOS => 'IOS',
      _ => 'UNKNOWN',
    };
  }

  void _handleTarget(RemoteMessage message) {
    final rawTarget = message.data['target_url'] ?? message.data['action_url'];
    if (rawTarget is! String || rawTarget.isEmpty) return;
    final uri = Uri.tryParse(rawTarget);
    if (uri == null || uri.path.isEmpty || !uri.path.startsWith('/')) return;
    final target = '${uri.path}${uri.hasQuery ? '?${uri.query}' : ''}';
    if (_isSafeTarget(uri.path)) _onTarget?.call(target);
  }

  bool _isSafeTarget(String path) {
    const allowedPrefixes = [
      '/user',
      '/charity',
      '/superadmin',
      '/campaigns',
      '/ledger',
      '/impact',
      '/legal',
      '/chatbot',
    ];
    return allowedPrefixes.any(
      (prefix) => path == prefix || path.startsWith('$prefix/'),
    );
  }

  Future<void> _stopSubscriptions() async {
    await _tokenRefreshSubscription?.cancel();
    await _foregroundSubscription?.cancel();
    await _openedSubscription?.cancel();
    _tokenRefreshSubscription = null;
    _foregroundSubscription = null;
    _openedSubscription = null;
  }

  void dispose() {
    unawaited(_stopSubscriptions());
    unawaited(_messageController.close());
  }
}
