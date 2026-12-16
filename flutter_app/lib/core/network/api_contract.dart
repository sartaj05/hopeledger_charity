class ApiV1Contract {
  const ApiV1Contract._();

  static const version = 'v1';
  static const basePath = '/api/v1';
  static const contractRoute = '/';
  static const healthRoute = '/health/';
  static const publicCampaignsRoute = '/charities/campaigns/public/';
  static const publicLedgerRoute = '/donations/ledger/';

  static bool hasHealthShape(Map<String, dynamic> body) {
    return body.containsKey('status') &&
        body.containsKey('database') &&
        body.containsKey('storage');
  }

  static bool hasPublicListShape(Object? body) {
    if (body is List) return true;
    if (body is Map) return body['results'] is List;
    return false;
  }
}
