import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/localization/app_localizations.dart';
import 'core/network/api_client.dart';
import 'core/reliability/mobile_reliability.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/application/auth_controller.dart';
import 'features/notifications/data/push_notification_service.dart';
import 'features/settings/data/locale_controller.dart';
import 'routing/app_router.dart';

class HopeLedgerApp extends ConsumerStatefulWidget {
  const HopeLedgerApp({super.key});

  @override
  ConsumerState<HopeLedgerApp> createState() => _HopeLedgerAppState();
}

class _HopeLedgerAppState extends ConsumerState<HopeLedgerApp>
    with WidgetsBindingObserver {
  final _scaffoldMessengerKey = GlobalKey<ScaffoldMessengerState>();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    Future<void>.microtask(() async {
      await ref.read(localeControllerProvider.notifier).loadSavedLocale();
      await ref.read(authControllerProvider.notifier).restoreSession();
      await _flushRetryQueue();
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) unawaited(_flushRetryQueue());
  }

  Future<void> _flushRetryQueue() async {
    try {
      await ref
          .read(mobileRetryQueueProvider)
          .flush(ref.read(apiClientProvider).dio);
    } on Object catch (error, stack) {
      await MobileCrashReporter().record(error, stack, source: 'retry_queue');
    }
  }

  Future<void> _initializePushNotifications() async {
    final router = ref.read(appRouterProvider);
    await ref
        .read(pushNotificationServiceProvider)
        .initialize(
          locale: ref.read(localeControllerProvider).languageCode,
          onTarget: router.go,
          onForegroundMessage: (message) {
            final notification = message.notification;
            final text = [notification?.title, notification?.body]
                .whereType<String>()
                .where((value) => value.trim().isNotEmpty)
                .join(': ');
            if (text.isNotEmpty) {
              _scaffoldMessengerKey.currentState?.showSnackBar(
                SnackBar(content: Text(text)),
              );
            }
          },
        );
  }

  @override
  Widget build(BuildContext context) {
    ref.listen(authControllerProvider, (previous, next) {
      if (next.status == AuthStatus.authenticated) {
        unawaited(_initializePushNotifications());
      }
    });
    ref.listen(localeControllerProvider, (previous, next) {
      unawaited(
        ref
            .read(pushNotificationServiceProvider)
            .updateLocale(next.languageCode),
      );
    });
    return MaterialApp.router(
      title: 'HopeLedger',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      scaffoldMessengerKey: _scaffoldMessengerKey,
      locale: ref.watch(localeControllerProvider),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      routerConfig: ref.watch(appRouterProvider),
    );
  }
}
