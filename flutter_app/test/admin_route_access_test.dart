import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/routing/app_router.dart';

void main() {
  test('keeps fraud, audit, and analytics SuperAdmin-only', () {
    expect(isSuperAdminOnlyPath('/superadmin/fraud'), isTrue);
    expect(isSuperAdminOnlyPath('/superadmin/audit-logs'), isTrue);
    expect(isSuperAdminOnlyPath('/superadmin/analytics'), isTrue);
    expect(isSuperAdminOnlyPath('/superadmin/approvals'), isFalse);
    expect(isSuperAdminOnlyPath('/user/dashboard'), isFalse);
  });
}
