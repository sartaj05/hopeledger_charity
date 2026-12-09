import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hopeledger_app/app.dart';

void main() {
  testWidgets('renders the HopeLedger foundation screen', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: HopeLedgerApp()));
    await tester.pumpAndSettle();

    expect(find.text('HopeLedger'), findsOneWidget);
    expect(
      find.text('Trusted giving, built around transparency.'),
      findsOneWidget,
    );
    expect(find.text('Django API ready'), findsOneWidget);
  });

  testWidgets('login screen validates required credentials', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: HopeLedgerApp()));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Continue to sign in'));
    await tester.pumpAndSettle();

    expect(find.text('Welcome back'), findsOneWidget);
    await tester.tap(find.text('Sign in'));
    await tester.pump();

    expect(find.text('Enter your username or email'), findsOneWidget);
    expect(find.text('Enter your password'), findsOneWidget);
  });
}
