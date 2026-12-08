import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/donor_dashboard_models.dart';
import '../data/donor_dashboard_repository.dart';

final donorDashboardProvider = FutureProvider<DonorDashboardData>((ref) {
  return ref.watch(donorDashboardRepositoryProvider).load();
});
