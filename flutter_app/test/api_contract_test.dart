import 'package:flutter_test/flutter_test.dart';

import 'package:hopeledger_app/core/config/app_config.dart';
import 'package:hopeledger_app/core/network/api_contract.dart';

void main() {
  test('mobile client targets the stable v1 contract', () {
    expect(ApiV1Contract.version, 'v1');
    expect(ApiV1Contract.basePath, '/api/v1');
    expect(ApiV1Contract.healthRoute, '/health/');
    expect(AppConfig.apiBaseUrl.endsWith('/api/v1'), isTrue);
  });

  test('mobile contract validators accept backend public response shapes', () {
    expect(
      ApiV1Contract.hasHealthShape({
        'status': 'ok',
        'database': 'ok',
        'storage': 'ok',
      }),
      isTrue,
    );
    expect(ApiV1Contract.hasPublicListShape({'results': <Object>[]}), isTrue);
    expect(ApiV1Contract.hasPublicListShape({'unexpected': true}), isFalse);
  });
}
