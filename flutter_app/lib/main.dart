import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app.dart';
import 'core/reliability/mobile_reliability.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  MobileCrashReporter().install();
  runApp(const ProviderScope(child: HopeLedgerApp()));
}
