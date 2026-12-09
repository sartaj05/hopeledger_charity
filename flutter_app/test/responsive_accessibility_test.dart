import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hopeledger_app/features/auth/presentation/login_page.dart';
import 'package:hopeledger_app/features/home/presentation/landing_page.dart';

Widget _compactApp(Widget child) {
  return MediaQuery(
    data: const MediaQueryData(
      size: Size(320, 640),
      textScaler: TextScaler.linear(1.3),
    ),
    child: ProviderScope(child: MaterialApp(home: child)),
  );
}

void main() {
  testWidgets('landing content remains usable at compact width', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await tester.pumpWidget(_compactApp(const LandingPage()));
    await tester.pumpAndSettle();

    expect(
      find.text('Trusted giving, built around transparency.'),
      findsOneWidget,
    );
    expect(find.text('Continue to sign in'), findsOneWidget);
    expect(find.bySemanticsLabel(RegExp('HopeLedger')), findsWidgets);
    expect(tester.takeException(), isNull);
    semantics.dispose();
  });

  testWidgets(
    'login fields and validation remain accessible at compact width',
    (tester) async {
      final semantics = tester.ensureSemantics();
      await tester.pumpWidget(_compactApp(const LoginPage()));
      await tester.pumpAndSettle();

      expect(find.bySemanticsLabel('Username or email'), findsOneWidget);
      expect(find.bySemanticsLabel('Password'), findsOneWidget);
      await tester.tap(find.text('Sign in'));
      await tester.pump();

      expect(find.text('Enter your username or email'), findsOneWidget);
      expect(find.text('Enter your password'), findsOneWidget);
      expect(tester.takeException(), isNull);
      semantics.dispose();
    },
  );
}
