import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/features/auth/data/auth_models.dart';

void main() {
  test('maps the Django profile shape into an AuthUser', () {
    final user = AuthUser.fromJson({
      'id': 42,
      'username': 'donor42',
      'email': 'donor42@example.com',
      'phone_number': '9876543210',
      'phone_verified': true,
      'role': 'NORMAL_USER',
      'charity_registration_number': null,
      'is_verified': true,
      'is_blocked': false,
      'profile_image': null,
      'address': 'Pune',
      'created_at': '2026-12-08T10:00:00Z',
    });

    expect(user.id, 42);
    expect(user.displayName, 'donor42');
    expect(user.isNormalUser, isTrue);
    expect(user.phoneVerified, isTrue);
    expect(user.address, 'Pune');
    expect(user.toJson()['email'], 'donor42@example.com');
  });
}
