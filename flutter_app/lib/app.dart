import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/theme/app_theme.dart';
import 'features/auth/application/auth_controller.dart';
import 'routing/app_router.dart';

class HopeLedgerApp extends ConsumerStatefulWidget {
  const HopeLedgerApp({super.key});

  @override
  ConsumerState<HopeLedgerApp> createState() => _HopeLedgerAppState();
}

class _HopeLedgerAppState extends ConsumerState<HopeLedgerApp> {
  @override
  void initState() {
    super.initState();
    Future<void>.microtask(
      () => ref.read(authControllerProvider.notifier).restoreSession(),
    );
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: 'HopeLedger',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      routerConfig: ref.watch(appRouterProvider),
    );
  }
}
