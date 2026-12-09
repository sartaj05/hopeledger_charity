import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/app_localizations.dart';
import '../../../core/network/api_client.dart';

final localeControllerProvider = NotifierProvider<LocaleController, Locale>(
  LocaleController.new,
);

class LocaleController extends Notifier<Locale> {
  @override
  Locale build() => AppLocalizations.supportedLocales.first;

  Future<void> loadSavedLocale() async {
    final code = await ref.read(secureTokenStorageProvider).readLocale();
    if (code == null ||
        !AppLocalizations.supportedLocales.any(
          (locale) => locale.languageCode == code,
        )) {
      return;
    }
    state = Locale(code);
  }

  Future<void> setLocale(Locale locale) async {
    if (!AppLocalizations.supportedLocales.any(
      (supported) => supported.languageCode == locale.languageCode,
    )) {
      return;
    }
    state = Locale(locale.languageCode);
    await ref.read(secureTokenStorageProvider).saveLocale(locale.languageCode);
  }
}
