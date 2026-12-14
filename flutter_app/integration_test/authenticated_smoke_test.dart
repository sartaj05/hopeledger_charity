import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:integration_test/integration_test.dart';
import 'package:hopeledger_app/app.dart';

const _e2eLogin = String.fromEnvironment('E2E_LOGIN');
const _e2ePassword = String.fromEnvironment('E2E_PASSWORD');
const _expectedRole = String.fromEnvironment(
  'E2E_EXPECTED_ROLE',
  defaultValue: 'NORMAL_USER',
);

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('authenticated user can reach a protected workspace', (
    tester,
  ) async {
    // Local runs remain safe without credentials. CI enables this test only
    // when staging credentials are provided as GitHub Actions secrets.
    if (_e2eLogin.isEmpty || _e2ePassword.isEmpty) return;

    await tester.pumpWidget(const ProviderScope(child: HopeLedgerApp()));
    await tester.pumpAndSettle(const Duration(seconds: 2));

    if (find.text('Continue to sign in').evaluate().isNotEmpty) {
      await tester.tap(find.text('Continue to sign in'));
      await tester.pumpAndSettle();
    }

    final fields = find.byType(TextFormField);
    expect(fields, findsNWidgets(2));
    await tester.enterText(fields.at(0), _e2eLogin);
    await tester.enterText(fields.at(1), _e2ePassword);
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle(const Duration(seconds: 12));

    expect(find.byIcon(Icons.logout), findsOneWidget);
    expect(find.text('Workspace modules'), findsOneWidget);
    final expectedWorkspace = switch (_expectedRole) {
      'CHARITY' => 'Charity workspace',
      'SUPERADMIN' || 'VERIFICATION_OFFICER' => 'Administration workspace',
      _ => 'Donor workspace',
    };
    expect(find.text(expectedWorkspace), findsOneWidget);
  });
}
