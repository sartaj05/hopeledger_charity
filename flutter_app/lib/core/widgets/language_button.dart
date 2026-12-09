import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../localization/app_localizations.dart';

class LanguageButton extends StatelessWidget {
  const LanguageButton({super.key});

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: context.l10n.t('language_button_hint'),
      onPressed: () => context.go('/language'),
      icon: const Icon(Icons.language_outlined),
    );
  }
}
