import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hopeledger_app/app.dart';

void main() {
  testWidgets('renders the HopeLedger foundation screen', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: HopeLedgerApp()));

    expect(find.text('HopeLedger'), findsOneWidget);
    expect(
      find.text('Trusted giving, built around transparency.'),
      findsOneWidget,
    );
    expect(find.text('Django API ready'), findsOneWidget);
  });
}
