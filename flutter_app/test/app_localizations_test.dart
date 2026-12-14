import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hopeledger_app/core/localization/app_localizations.dart';

void main() {
  test('translates supported locales and interpolates values', () {
    const english = AppLocalizations(Locale('en'));
    const hindi = AppLocalizations(Locale('hi'));

    expect(english.t('sign_in'), 'Sign in');
    expect(hindi.t('sign_in'), isNot('Sign in'));
    expect(english.format('welcome_user', {'name': 'Asha'}), 'Welcome, Asha.');
    expect(hindi.format('welcome_user', {'name': 'Asha'}), contains('Asha'));
  });

  test('falls back to English for unsupported locale and unknown keys', () {
    const french = AppLocalizations(Locale('fr'));

    expect(french.t('sign_in'), 'Sign in');
    expect(french.t('missing_key'), 'missing_key');
  });

  test('keeps the supported Hindi catalog complete with English keys', () {
    expect(AppLocalizations.missingEnglishKeysFor(const Locale('hi')), isEmpty);
    expect(
      AppLocalizations.keysFor(const Locale('hi')),
      containsAll(AppLocalizations.keysFor(const Locale('en'))),
    );
  });
}
