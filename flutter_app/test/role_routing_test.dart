import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/auth/application/auth_controller.dart';

void main() {
  test('maps each API role to its protected workspace', () {
    expect(roleHomePath('NORMAL_USER'), '/user/dashboard');
    expect(roleHomePath('CHARITY'), '/charity/dashboard');
    expect(roleHomePath('SUPERADMIN'), '/superadmin/dashboard');
    expect(roleHomePath('VERIFICATION_OFFICER'), '/superadmin/dashboard');
  });
}
