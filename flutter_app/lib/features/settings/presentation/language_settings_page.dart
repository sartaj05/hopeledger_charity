import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/app_localizations.dart';
import '../data/locale_controller.dart';

class LanguageSettingsPage extends ConsumerWidget {
  const LanguageSettingsPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final currentLocale = ref.watch(localeControllerProvider);
    final l10n = context.l10n;
    return Scaffold(
      appBar: AppBar(title: Text(l10n.t('language_settings'))),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 36),
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 640),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        l10n.t('language'),
                        style: Theme.of(context).textTheme.headlineSmall
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        l10n.t('select_language'),
                        style: Theme.of(context).textTheme.bodyLarge,
                      ),
                      const SizedBox(height: 20),
                      RadioGroup<Locale>(
                        groupValue: currentLocale,
                        onChanged: (value) {
                          if (value != null) {
                            ref
                                .read(localeControllerProvider.notifier)
                                .setLocale(value);
                          }
                        },
                        child: Column(
                          children: [
                            for (final locale
                                in AppLocalizations.supportedLocales)
                              RadioListTile<Locale>(
                                value: locale,
                                title: Text(_languageName(l10n, locale)),
                                subtitle: Text(
                                  locale.languageCode.toUpperCase(),
                                ),
                              ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        l10n.t('language_saved'),
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  String _languageName(AppLocalizations l10n, Locale locale) {
    return locale.languageCode == 'hi' ? l10n.t('hindi') : l10n.t('english');
  }
}
