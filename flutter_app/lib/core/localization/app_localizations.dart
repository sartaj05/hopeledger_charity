import 'package:flutter/material.dart';

class AppLocalizations {
  const AppLocalizations(this.locale);

  static const supportedLocales = [Locale('en'), Locale('hi')];
  static const delegate = _AppLocalizationsDelegate();

  final Locale locale;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations) ??
        const AppLocalizations(Locale('en'));
  }

  String get languageCode => locale.languageCode;

  static List<String> missingEnglishKeysFor(Locale locale) {
    final english = _translations['en']!;
    final translated = _translations[locale.languageCode] ?? const {};
    return english.keys
        .where(
          (key) =>
              !translated.containsKey(key) || translated[key]!.trim().isEmpty,
        )
        .toList(growable: false);
  }

  static Set<String> keysFor(Locale locale) =>
      (_translations[locale.languageCode] ?? const {}).keys.toSet();

  String t(String key) {
    return _translations[locale.languageCode]?[key] ??
        _translations['en']![key] ??
        key;
  }

  String format(String key, Map<String, Object> values) {
    var value = t(key);
    for (final entry in values.entries) {
      value = value.replaceAll('{${entry.key}}', '${entry.value}');
    }
    return value;
  }

  static const _translations = <String, Map<String, String>>{
    'en': {
      'app_name': 'HopeLedger',
      'language': 'Language',
      'english': 'English',
      'hindi': 'हिन्दी',
      'change_language': 'Change language',
      'language_settings': 'Language settings',
      'select_language': 'Select the language used across HopeLedger.',
      'language_saved': 'Language preference saved.',
      'trusted_giving': 'Trusted giving, built around transparency.',
      'landing_description':
          'HopeLedger brings donors, charities, and administrators into one secure workflow for meaningful help and accountable impact.',
      'continue_sign_in': 'Continue to sign in',
      'explore_charities': 'Explore approved charities',
      'explore_campaigns': 'Explore public campaigns',
      'view_public_ledger': 'View public donation ledger',
      'see_impact_report': 'See our impact report',
      'clearer_path': 'A clearer path from need to impact',
      'landing_trust':
          'The mobile client uses the same Django permissions, verification rules, payment flows, and audit trail as the existing web platform.',
      'flutter_foundation': 'Flutter foundation',
      'django_api_ready': 'Django API ready',
      'secure_token_storage': 'Secure token storage',
      'feature_routing_ready': 'Feature routing ready',
      'welcome_back': 'Welcome back',
      'sign_in_continue': 'Sign in to continue to your HopeLedger workspace.',
      'username_or_email': 'Username or email',
      'password': 'Password',
      'enter_username_or_email': 'Enter your username or email',
      'enter_password': 'Enter your password',
      'sign_in': 'Sign in',
      'credentials_checked':
          'Your credentials are checked by the existing Django API and the session is stored securely on this device.',
      'profile_settings': 'Profile settings',
      'notifications': 'Notifications',
      'my_help_requests': 'My help requests',
      'public_campaigns': 'Public campaigns',
      'donation_history': 'Donation history',
      'donor_analytics': 'Giving analytics',
      'refresh_analytics': 'Refresh giving analytics',
      'donor_analytics_description':
          'Understand your giving trends, consistency, destinations, and receipt delivery in one private view.',
      'no_analytics_data': 'No analytics data yet.',
      'charity_impact_dashboard': 'Charity impact dashboard',
      'refresh_charity_impact_dashboard': 'Refresh charity impact dashboard',
      'recurring_donations': 'Recurring donations',
      'public_ledger': 'Public ledger',
      'sign_out': 'Sign out',
      'donor_workspace': 'Donor workspace',
      'charity_workspace': 'Charity workspace',
      'administration_workspace': 'Administration workspace',
      'welcome_user': 'Welcome, {name}.',
      'donor_workspace_description':
          'Discover verified charities, support help requests, and follow your giving history transparently.',
      'donor_giving_description':
          'Create requests, follow verification, and keep every contribution visible in one place.',
      'verified_history_one': '{count} verified request in your history',
      'verified_history_many': '{count} verified requests in your history',
      'charity_workspace_description':
          'Manage your organization profile, campaigns, verification documents, and donation impact from one place.',
      'administration_workspace_description':
          'Review platform activity, verification queues, donations, and audit signals with least-privilege access.',
      'workspace_modules': 'Workspace modules',
      'charity_profile': 'Charity profile',
      'verification_documents': 'Verification documents',
      'approval_queues': 'Approval queues',
      'analytics': 'Analytics',
      'fraud_alerts': 'Fraud alerts',
      'audit_logs': 'Audit logs',
      'give_help': 'Give help',
      'campaigns': 'Campaigns',
      'documents': 'Documents',
      'overview': 'Overview',
      'approvals': 'Approvals',
      'audit_reports': 'Audit and reports',
      'organization_profile': 'Organization profile',
      'recent_notifications': 'Recent notifications',
      'help_requests_section': 'My help requests',
      'recent_donations': 'Recent donations',
      'total_requests': 'Total requests',
      'pending_review': 'Pending review',
      'verified_requests': 'Verified requests',
      'total_donated': 'Total donated',
      'caught_up': 'You are all caught up.',
      'help_requests_appear': 'Your help requests will appear here.',
      'donation_history_appear': 'Your donation history will appear here.',
      'view_history_receipts': 'View full history and receipts',
      'manage_recurring_donations': 'Manage recurring donations',
      'try_again': 'Try again',
      'impact_report': 'Impact report',
      'refresh_impact_report': 'Refresh impact report',
      'giving_measured': 'Giving, measured clearly',
      'impact_description':
          'See how successful donations support people, campaigns, and verified charities. This report uses aggregate data and never exposes donor identities.',
      'reporting_period': 'Reporting period',
      'last_30_days': 'Last 30 days',
      'last_90_days': 'Last 90 days',
      'last_12_months': 'Last 12 months',
      'total_supported': 'Total supported',
      'successful_donations': 'Successful donations',
      'people_supported': 'People supported',
      'charities_reached': 'Charities reached',
      'where_donations_went': 'Where donations went',
      'help_request_causes': 'Help-request causes',
      'monthly_giving_trend': 'Monthly giving trend',
      'no_impact_data': 'No impact data yet',
      'no_successful_donations': 'No successful donations in this period.',
      'no_help_request_donations': 'No help-request donations in this period.',
      'impact_empty_description':
          'Successful donations will appear here as aggregate impact metrics.',
      'recurring_title': 'Recurring donations',
      'refresh_recurring': 'Refresh recurring donations',
      'keep_support_going': 'Keep your support going',
      'recurring_description':
          'Review, pause, resume, or cancel the recurring donations you have authorized through Razorpay.',
      'no_recurring': 'No recurring donations yet',
      'no_recurring_description':
          'Choose the recurring option when donating to a campaign to keep your support going.',
      'pause': 'Pause',
      'resume': 'Resume',
      'cancel': 'Cancel',
      'cancel_recurring_title': 'Cancel recurring donation?',
      'keep_it': 'Keep it',
      'cancel_schedule': 'Cancel schedule',
      'recurring_status': 'Recurring donation status',
      'successful_donation_one': '1 successful donation',
      'successful_donation_many': '{count} successful donations',
      'funding_progress': '{label} funding progress',
      'trend_donations': '{label} donations',
      'successful_charge_one': '1 successful charge',
      'successful_charge_many': '{count} successful charges',
      'next_charge': 'next charge {date}',
      'authorization_pending':
          'Authorization is waiting for confirmation. Complete the Razorpay checkout from the campaign page.',
      'cancel_future_message':
          'Future {frequency} contributions to {target} will stop.',
      'recurring_updated': 'Recurring donation {status}.',
      'language_button_hint': 'Choose language',
      'chatbot_title': 'HopeLedger Assistant',
      'chatbot_policy': 'Policy-aware support',
      'chatbot_welcome':
          'Namaste! I can help with donations, receipts, privacy rights, FCRA questions, refunds, and support tickets.',
      'chatbot_placeholder': 'Ask about payments or receipts...',
      'chatbot_send': 'Send message',
      'chatbot_ticket_created': 'Support ticket #{id} created.',
      'explore_help_requests': 'Explore verified help requests',
      'privacy_notice': 'Privacy notice',
      'grievance_support': 'Grievance support',
      'refresh_campaigns': 'Refresh campaigns',
      'search_campaigns': 'Search campaigns',
      'filter_by_state': 'Filter by state',
      'all_states': 'All states',
      'newest': 'Newest',
      'oldest': 'Oldest',
      'sort_campaigns': 'Sort campaigns',
      'most_raised': 'Most raised',
      'largest_goal': 'Largest goal',
      'previous_page': 'Previous page',
      'next_page': 'Next page',
      'page_number': 'Page {page}',
      'refresh_charities': 'Refresh charities',
      'search_charities': 'Search charities',
      'sort_charities': 'Sort charities',
      'name_a_to_z': 'Name A-Z',
      'most_received': 'Most received',
      'refresh_help_requests': 'Refresh help requests',
      'search_help_requests': 'Search requests',
      'all_categories': 'All categories',
      'sort_requests': 'Sort requests',
      'urgent_first': 'Urgent first',
      'largest_need': 'Largest need',
      'category': 'Category',
      'help_request': 'Help request',
      'clear_search': 'Clear search',
    },
    'hi': {
      'app_name': 'HopeLedger',
      'language': 'भाषा',
      'english': 'English',
      'hindi': 'हिन्दी',
      'change_language': 'भाषा बदलें',
      'language_settings': 'भाषा सेटिंग्स',
      'select_language': 'HopeLedger में उपयोग की जाने वाली भाषा चुनें।',
      'language_saved': 'भाषा की पसंद सहेज ली गई है।',
      'trusted_giving': 'पारदर्शिता पर आधारित भरोसेमंद दान।',
      'landing_description':
          'HopeLedger दाताओं, संस्थाओं और प्रशासकों को सार्थक सहायता और जवाबदेह प्रभाव के लिए एक सुरक्षित प्रक्रिया में जोड़ता है।',
      'continue_sign_in': 'साइन इन करना जारी रखें',
      'explore_charities': 'स्वीकृत संस्थाएँ देखें',
      'explore_campaigns': 'सार्वजनिक अभियान देखें',
      'view_public_ledger': 'सार्वजनिक दान लेजर देखें',
      'see_impact_report': 'हमारी प्रभाव रिपोर्ट देखें',
      'clearer_path': 'ज़रूरत से प्रभाव तक एक स्पष्ट रास्ता',
      'landing_trust':
          'मोबाइल ऐप वही Django अनुमतियाँ, सत्यापन नियम, भुगतान प्रक्रिया और ऑडिट ट्रेल उपयोग करता है जो वेब प्लेटफ़ॉर्म में है।',
      'flutter_foundation': 'Flutter आधार',
      'django_api_ready': 'Django API तैयार',
      'secure_token_storage': 'सुरक्षित टोकन संग्रहण',
      'feature_routing_ready': 'फीचर रूटिंग तैयार',
      'welcome_back': 'वापसी पर स्वागत है',
      'sign_in_continue':
          'अपने HopeLedger कार्यक्षेत्र में जाने के लिए साइन इन करें।',
      'username_or_email': 'उपयोगकर्ता नाम या ईमेल',
      'password': 'पासवर्ड',
      'enter_username_or_email': 'उपयोगकर्ता नाम या ईमेल दर्ज करें',
      'enter_password': 'पासवर्ड दर्ज करें',
      'sign_in': 'साइन इन',
      'credentials_checked':
          'आपकी जानकारी मौजूदा Django API से जाँची जाती है और सत्र इस डिवाइस पर सुरक्षित रूप से रखा जाता है।',
      'profile_settings': 'प्रोफ़ाइल सेटिंग्स',
      'notifications': 'सूचनाएँ',
      'my_help_requests': 'मेरी सहायता अर्ज़ियाँ',
      'public_campaigns': 'सार्वजनिक अभियान',
      'donation_history': 'दान इतिहास',
      'donor_analytics': 'दान विश्लेषण',
      'refresh_analytics': 'दान विश्लेषण रीफ्रेश करें',
      'donor_analytics_description':
          'एक निजी दृश्य में अपने दान की प्रवृत्ति, निरंतरता, गंतव्य और रसीद वितरण को समझें।',
      'no_analytics_data': 'अभी तक कोई विश्लेषण डेटा नहीं है।',
      'charity_impact_dashboard': 'संस्था प्रभाव डैशबोर्ड',
      'refresh_charity_impact_dashboard': 'संस्था प्रभाव डैशबोर्ड रीफ्रेश करें',
      'recurring_donations': 'नियमित दान',
      'public_ledger': 'सार्वजनिक लेजर',
      'sign_out': 'साइन आउट',
      'donor_workspace': 'दाता कार्यक्षेत्र',
      'charity_workspace': 'संस्था कार्यक्षेत्र',
      'administration_workspace': 'प्रशासन कार्यक्षेत्र',
      'welcome_user': 'स्वागत है, {name}।',
      'donor_workspace_description':
          'सत्यापित संस्थाओं को खोजें, सहायता अर्ज़ियों का समर्थन करें और अपने दान इतिहास को पारदर्शिता से देखें।',
      'donor_giving_description':
          'अर्ज़ियाँ बनाएँ, सत्यापन देखें और हर योगदान को एक जगह पारदर्शी रखें।',
      'verified_history_one': 'आपके इतिहास में {count} सत्यापित अर्ज़ी',
      'verified_history_many': 'आपके इतिहास में {count} सत्यापित अर्ज़ियाँ',
      'charity_workspace_description':
          'अपनी संस्था प्रोफ़ाइल, अभियानों, सत्यापन दस्तावेज़ों और दान प्रभाव को एक जगह से प्रबंधित करें।',
      'administration_workspace_description':
          'कम से कम आवश्यक अधिकारों के साथ प्लेटफ़ॉर्म गतिविधि, सत्यापन कतार, दान और ऑडिट संकेतों की समीक्षा करें।',
      'workspace_modules': 'कार्यस्थान मॉड्यूल',
      'charity_profile': 'संस्था प्रोफ़ाइल',
      'verification_documents': 'सत्यापन दस्तावेज़',
      'approval_queues': 'स्वीकृति कतारें',
      'analytics': 'विश्लेषण',
      'fraud_alerts': 'धोखाधड़ी चेतावनियाँ',
      'audit_logs': 'ऑडिट लॉग',
      'give_help': 'सहायता दें',
      'campaigns': 'अभियान',
      'documents': 'दस्तावेज़',
      'overview': 'अवलोकन',
      'approvals': 'स्वीकृतियाँ',
      'audit_reports': 'ऑडिट और रिपोर्ट',
      'organization_profile': 'संस्था प्रोफ़ाइल',
      'recent_notifications': 'हाल की सूचनाएँ',
      'help_requests_section': 'मेरी सहायता अर्ज़ियाँ',
      'recent_donations': 'हाल के दान',
      'total_requests': 'कुल अर्ज़ियाँ',
      'pending_review': 'समीक्षा लंबित',
      'verified_requests': 'सत्यापित अर्ज़ियाँ',
      'total_donated': 'कुल दान',
      'caught_up': 'आपकी सभी सूचनाएँ देख ली गई हैं।',
      'help_requests_appear': 'आपकी सहायता अर्ज़ियाँ यहाँ दिखाई देंगी।',
      'donation_history_appear': 'आपका दान इतिहास यहाँ दिखाई देगा।',
      'view_history_receipts': 'पूरा इतिहास और रसीदें देखें',
      'manage_recurring_donations': 'नियमित दान प्रबंधित करें',
      'try_again': 'फिर कोशिश करें',
      'impact_report': 'प्रभाव रिपोर्ट',
      'refresh_impact_report': 'प्रभाव रिपोर्ट रीफ़्रेश करें',
      'giving_measured': 'दान का प्रभाव स्पष्ट रूप से देखें',
      'impact_description':
          'देखें कि सफल दान लोगों, अभियानों और सत्यापित संस्थाओं की सहायता कैसे करते हैं। यह रिपोर्ट केवल समग्र आँकड़े दिखाती है और दाताओं की पहचान साझा नहीं करती।',
      'reporting_period': 'रिपोर्ट अवधि',
      'last_30_days': 'पिछले 30 दिन',
      'last_90_days': 'पिछले 90 दिन',
      'last_12_months': 'पिछले 12 महीने',
      'total_supported': 'कुल सहायता',
      'successful_donations': 'सफल दान',
      'people_supported': 'सहायता प्राप्त लोग',
      'charities_reached': 'सहायता प्राप्त संस्थाएँ',
      'where_donations_went': 'दान कहाँ पहुँचे',
      'help_request_causes': 'सहायता अर्ज़ी के कारण',
      'monthly_giving_trend': 'मासिक दान रुझान',
      'no_impact_data': 'अभी प्रभाव आँकड़े नहीं हैं',
      'no_successful_donations': 'इस अवधि में कोई सफल दान नहीं है।',
      'no_help_request_donations':
          'इस अवधि में सहायता-अर्ज़ी के लिए कोई दान नहीं है।',
      'impact_empty_description':
          'सफल दान यहाँ समग्र प्रभाव आँकड़ों के रूप में दिखाई देंगे।',
      'recurring_title': 'नियमित दान',
      'refresh_recurring': 'नियमित दान रीफ़्रेश करें',
      'keep_support_going': 'अपना सहयोग जारी रखें',
      'recurring_description':
          'Razorpay के माध्यम से अधिकृत नियमित दानों की समीक्षा, रोकथाम, पुनः आरंभ या रद्द करें।',
      'no_recurring': 'अभी कोई नियमित दान नहीं है',
      'no_recurring_description':
          'किसी अभियान को दान देते समय नियमित विकल्प चुनें और अपना सहयोग जारी रखें।',
      'pause': 'रोकें',
      'resume': 'फिर शुरू करें',
      'cancel': 'रद्द करें',
      'cancel_recurring_title': 'नियमित दान रद्द करें?',
      'keep_it': 'जारी रखें',
      'cancel_schedule': 'शेड्यूल रद्द करें',
      'recurring_status': 'नियमित दान स्थिति',
      'successful_donation_one': '1 सफल दान',
      'successful_donation_many': '{count} सफल दान',
      'funding_progress': '{label} सहायता प्रगति',
      'trend_donations': '{label} दान',
      'successful_charge_one': '1 सफल शुल्क',
      'successful_charge_many': '{count} सफल शुल्क',
      'next_charge': 'अगला शुल्क {date}',
      'authorization_pending':
          'अनुमति की पुष्टि की प्रतीक्षा है। अभियान पृष्ठ से Razorpay चेकआउट पूरा करें।',
      'cancel_future_message':
          '{target} के लिए भविष्य के {frequency} योगदान रुक जाएंगे।',
      'recurring_updated': 'नियमित दान {status}।',
      'language_button_hint': 'भाषा चुनें',
      'chatbot_title': 'HopeLedger सहायक',
      'chatbot_policy': 'नीति-आधारित सहायता',
      'chatbot_welcome':
          'नमस्ते! मैं दान, रसीद, गोपनीयता अधिकार, FCRA प्रश्न, रिफंड और सहायता टिकट में मदद कर सकता हूँ।',
      'chatbot_placeholder': 'भुगतान या रसीद के बारे में पूछें...',
      'chatbot_send': 'संदेश भेजें',
      'chatbot_ticket_created': 'सहायता टिकट #{id} बनाया गया।',
      'explore_help_requests': 'सत्यापित सहायता अनुरोध देखें',
      'privacy_notice': 'गोपनीयता सूचना',
      'grievance_support': 'शिकायत सहायता',
      'refresh_campaigns': 'अभियान रीफ़्रेश करें',
      'search_campaigns': 'अभियान खोजें',
      'filter_by_state': 'राज्य से फ़िल्टर करें',
      'all_states': 'सभी राज्य',
      'newest': 'नवीनतम',
      'oldest': 'पुराने',
      'sort_campaigns': 'अभियान क्रमबद्ध करें',
      'most_raised': 'सबसे अधिक जुटाई गई राशि',
      'largest_goal': 'सबसे बड़ा लक्ष्य',
      'previous_page': 'पिछला पृष्ठ',
      'next_page': 'अगला पृष्ठ',
      'page_number': 'पृष्ठ {page}',
      'refresh_charities': 'संस्थाएँ रीफ़्रेश करें',
      'search_charities': 'संस्थाएँ खोजें',
      'sort_charities': 'संस्थाओं को क्रमबद्ध करें',
      'name_a_to_z': 'नाम A-Z',
      'most_received': 'सबसे अधिक प्राप्त राशि',
      'refresh_help_requests': 'सहायता अनुरोध रीफ़्रेश करें',
      'search_help_requests': 'अनुरोध खोजें',
      'all_categories': 'सभी श्रेणियाँ',
      'sort_requests': 'अनुरोध क्रमबद्ध करें',
      'urgent_first': 'तत्काल पहले',
      'largest_need': 'सबसे बड़ी आवश्यकता',
      'category': 'श्रेणी',
      'help_request': 'सहायता अनुरोध',
      'clear_search': 'खोज साफ़ करें',
    },
  };
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) => AppLocalizations.supportedLocales.any(
    (supported) => supported.languageCode == locale.languageCode,
  );

  @override
  Future<AppLocalizations> load(Locale locale) async =>
      AppLocalizations(locale);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

extension AppLocalizationsBuildContext on BuildContext {
  AppLocalizations get l10n => AppLocalizations.of(this);
}
