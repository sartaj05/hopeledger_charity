import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/charity_models.dart';
import '../data/charity_profile_repository.dart';

class CharityProfilePage extends ConsumerStatefulWidget {
  const CharityProfilePage({super.key});

  @override
  ConsumerState<CharityProfilePage> createState() => _CharityProfilePageState();
}

class _CharityProfilePageState extends ConsumerState<CharityProfilePage> {
  final _formKey = GlobalKey<FormState>();
  final _organizationName = TextEditingController();
  final _registrationNumber = TextEditingController();
  final _panNumber = TextEditingController();
  final _ngoDarpanId = TextEditingController();
  final _taxApprovalNumber = TextEditingController();
  final _contactPersonName = TextEditingController();
  final _contactEmail = TextEditingController();
  final _contactPhone = TextEditingController();
  final _address = TextEditingController();
  final _city = TextEditingController();
  final _state = TextEditingController();
  final _pincode = TextEditingController();
  final _mission = TextEditingController();
  final _website = TextEditingController();

  CharityProfile? _profile;
  String? _error;
  String? _success;
  bool _loading = true;
  bool _submitting = false;

  @override
  void initState() {
    super.initState();
    Future<void>.microtask(_loadProfile);
  }

  @override
  void dispose() {
    _organizationName.dispose();
    _registrationNumber.dispose();
    _panNumber.dispose();
    _ngoDarpanId.dispose();
    _taxApprovalNumber.dispose();
    _contactPersonName.dispose();
    _contactEmail.dispose();
    _contactPhone.dispose();
    _address.dispose();
    _city.dispose();
    _state.dispose();
    _pincode.dispose();
    _mission.dispose();
    _website.dispose();
    super.dispose();
  }

  Future<void> _loadProfile() async {
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
        _success = null;
      });
    }

    try {
      final profile = await ref
          .read(charityProfileRepositoryProvider)
          .loadMyProfile();
      if (!mounted) return;
      if (profile != null) _fillForm(profile);
      setState(() {
        _profile = profile;
        _loading = false;
      });
    } on CharityProfileFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    }
  }

  void _fillForm(CharityProfile profile) {
    _organizationName.text = profile.organizationName;
    _registrationNumber.text = profile.registrationNumber;
    _panNumber.text = profile.panNumber ?? '';
    _ngoDarpanId.text = profile.ngoDarpanId ?? '';
    _taxApprovalNumber.text = profile.taxApprovalNumber ?? '';
    _contactPersonName.text = profile.contactPersonName;
    _contactEmail.text = profile.contactEmail;
    _contactPhone.text = profile.contactPhone;
    _address.text = profile.address;
    _city.text = profile.city;
    _state.text = profile.state;
    _pincode.text = profile.pincode;
    _mission.text = profile.mission;
    _website.text = profile.website;
  }

  Map<String, dynamic> _formData() {
    return {
      'organization_name': _organizationName.text.trim(),
      'registration_number': _registrationNumber.text.trim(),
      'pan_number': _panNumber.text.trim().toUpperCase(),
      'ngo_darpan_id': _ngoDarpanId.text.trim(),
      'tax_approval_number': _taxApprovalNumber.text.trim(),
      'contact_person_name': _contactPersonName.text.trim(),
      'contact_email': _contactEmail.text.trim(),
      'contact_phone': _contactPhone.text.trim(),
      'address': _address.text.trim(),
      'city': _city.text.trim(),
      'state': _state.text.trim(),
      'pincode': _pincode.text.trim(),
      'mission': _mission.text.trim(),
      'website': _website.text.trim(),
    };
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final isCreating = _profile == null;
    setState(() {
      _submitting = true;
      _error = null;
      _success = null;
    });

    try {
      final repository = ref.read(charityProfileRepositoryProvider);
      final profile = _profile == null
          ? await repository.register(_formData())
          : await repository.update(_formData());
      if (!mounted) return;
      _fillForm(profile);
      setState(() {
        _profile = profile;
        _submitting = false;
        _success = isCreating
            ? 'Charity profile submitted for approval.'
            : 'Charity profile updated successfully.';
      });
    } on CharityProfileFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = error.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Charity profile'),
        actions: [
          IconButton(
            tooltip: 'Refresh profile',
            onPressed: _loading ? null : _loadProfile,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 36),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 960),
                    child: Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          _StatusCard(profile: _profile),
                          if (_error != null) ...[
                            const SizedBox(height: 14),
                            _MessageBanner(message: _error!, isError: true),
                          ],
                          if (_success != null) ...[
                            const SizedBox(height: 14),
                            _MessageBanner(message: _success!, isError: false),
                          ],
                          const SizedBox(height: 18),
                          Card(
                            child: Padding(
                              padding: const EdgeInsets.all(22),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  Text(
                                    _profile == null
                                        ? 'Submit organization details'
                                        : 'Update organization details',
                                    style: Theme.of(context)
                                        .textTheme
                                        .headlineSmall
                                        ?.copyWith(fontWeight: FontWeight.w800),
                                  ),
                                  const SizedBox(height: 8),
                                  Text(
                                    'These details are reviewed before a charity can receive donations or publish campaigns.',
                                    style: TextStyle(
                                      color: Colors.blueGrey.shade700,
                                      height: 1.45,
                                    ),
                                  ),
                                  const SizedBox(height: 22),
                                  _ResponsiveFields(
                                    children: [
                                      _field(
                                        controller: _organizationName,
                                        label: 'Organization name',
                                        icon: Icons.business_outlined,
                                        required: true,
                                      ),
                                      _field(
                                        controller: _registrationNumber,
                                        label: 'Registration number',
                                        icon: Icons.badge_outlined,
                                        required: true,
                                      ),
                                      _field(
                                        controller: _contactPersonName,
                                        label: 'Contact person name',
                                        icon: Icons.person_outline,
                                        required: true,
                                      ),
                                      _field(
                                        controller: _contactEmail,
                                        label: 'Contact email',
                                        icon: Icons.email_outlined,
                                        keyboardType:
                                            TextInputType.emailAddress,
                                        required: true,
                                        validator: _emailValidator,
                                      ),
                                      _field(
                                        controller: _contactPhone,
                                        label: 'Contact phone',
                                        icon: Icons.phone_outlined,
                                        keyboardType: TextInputType.phone,
                                        required: true,
                                      ),
                                      _field(
                                        controller: _website,
                                        label: 'Website (optional)',
                                        icon: Icons.language_outlined,
                                        keyboardType: TextInputType.url,
                                        validator: _websiteValidator,
                                      ),
                                      _field(
                                        controller: _panNumber,
                                        label: 'PAN number (optional)',
                                        icon: Icons.account_balance_outlined,
                                        textCapitalization:
                                            TextCapitalization.characters,
                                        validator: _panValidator,
                                      ),
                                      _field(
                                        controller: _ngoDarpanId,
                                        label: 'NGO Darpan ID (optional)',
                                        icon:
                                            Icons.assignment_turned_in_outlined,
                                      ),
                                      _field(
                                        controller: _taxApprovalNumber,
                                        label: 'Tax approval number (optional)',
                                        icon: Icons.receipt_long_outlined,
                                      ),
                                      _field(
                                        controller: _city,
                                        label: 'City',
                                        icon: Icons.location_city_outlined,
                                        required: true,
                                      ),
                                      _field(
                                        controller: _state,
                                        label: 'State',
                                        icon: Icons.map_outlined,
                                        required: true,
                                      ),
                                      _field(
                                        controller: _pincode,
                                        label: 'Pincode',
                                        icon: Icons.pin_drop_outlined,
                                        keyboardType: TextInputType.number,
                                        required: true,
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 16),
                                  _areaField(
                                    controller: _address,
                                    label: 'Office address',
                                    icon: Icons.home_work_outlined,
                                    required: true,
                                    maxLines: 3,
                                  ),
                                  const SizedBox(height: 16),
                                  _areaField(
                                    controller: _mission,
                                    label: 'Mission and work description',
                                    icon: Icons.volunteer_activism_outlined,
                                    required: true,
                                    maxLines: 5,
                                  ),
                                  const SizedBox(height: 22),
                                  FilledButton.icon(
                                    onPressed: _submitting ? null : _submit,
                                    icon: _submitting
                                        ? const SizedBox(
                                            width: 18,
                                            height: 18,
                                            child: CircularProgressIndicator(
                                              strokeWidth: 2,
                                            ),
                                          )
                                        : const Icon(Icons.arrow_forward),
                                    label: Text(
                                      _submitting
                                          ? 'Saving...'
                                          : _profile == null
                                          ? 'Submit for approval'
                                          : 'Save profile changes',
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(height: 14),
                          Text(
                            'Certificate and verification document uploads are handled in the next charity verification update.',
                            textAlign: TextAlign.center,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
    );
  }

  Widget _field({
    required TextEditingController controller,
    required String label,
    required IconData icon,
    bool required = false,
    TextInputType? keyboardType,
    TextCapitalization textCapitalization = TextCapitalization.none,
    String? Function(String?)? validator,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      textCapitalization: textCapitalization,
      decoration: InputDecoration(
        labelText: required ? '$label *' : label,
        prefixIcon: Icon(icon),
      ),
      validator: validator ?? (required ? _requiredValidator : null),
    );
  }

  Widget _areaField({
    required TextEditingController controller,
    required String label,
    required IconData icon,
    required bool required,
    required int maxLines,
  }) {
    return TextFormField(
      controller: controller,
      maxLines: maxLines,
      decoration: InputDecoration(
        labelText: required ? '$label *' : label,
        prefixIcon: Icon(icon),
        alignLabelWithHint: true,
      ),
      validator: required ? _requiredValidator : null,
    );
  }
}

class _ResponsiveFields extends StatelessWidget {
  const _ResponsiveFields({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 680 ? 2 : 1;
        final width = (constraints.maxWidth - ((columns - 1) * 14)) / columns;
        return Wrap(
          spacing: 14,
          runSpacing: 14,
          children: [
            for (final child in children) SizedBox(width: width, child: child),
          ],
        );
      },
    );
  }
}

class _StatusCard extends StatelessWidget {
  const _StatusCard({required this.profile});

  final CharityProfile? profile;

  @override
  Widget build(BuildContext context) {
    final status = profile?.verificationStatus ?? 'PROFILE_NOT_SUBMITTED';
    final isApproved = status == 'APPROVED' && profile?.isVerified == true;
    final isRejected = status == 'REJECTED';
    final color = isApproved
        ? Colors.green
        : isRejected
        ? Colors.red
        : status == 'PENDING'
        ? Colors.orange
        : Colors.blueGrey;
    final title = isApproved
        ? 'Approved charity'
        : isRejected
        ? 'Profile needs changes'
        : status == 'PENDING'
        ? 'Pending approval'
        : 'Profile not submitted';
    final message = isApproved
        ? 'Your charity is verified and can receive donations.'
        : isRejected
        ? profile?.rejectionReason ?? 'Review the profile details and resubmit.'
        : status == 'PENDING'
        ? 'Your profile is waiting for verification review.'
        : 'Submit the organization details to start the approval process.';

    return Card(
      color: color.withValues(alpha: 0.08),
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              isApproved ? Icons.verified_outlined : Icons.business_outlined,
              size: 34,
              color: color.shade700,
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      color: color.shade700,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(message, style: TextStyle(color: color.shade700)),
                  if (profile != null) ...[
                    const SizedBox(height: 10),
                    Text(
                      '${profile!.organizationName} · Registration ${profile!.registrationNumber}',
                      style: TextStyle(
                        color: color.shade700,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            Chip(
              label: Text(status.replaceAll('_', ' ')),
              backgroundColor: color.withValues(alpha: 0.14),
            ),
          ],
        ),
      ),
    );
  }
}

class _MessageBanner extends StatelessWidget {
  const _MessageBanner({required this.message, required this.isError});

  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isError ? scheme.errorContainer : scheme.secondaryContainer,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        message,
        style: TextStyle(
          color: isError
              ? scheme.onErrorContainer
              : scheme.onSecondaryContainer,
        ),
      ),
    );
  }
}

String? _requiredValidator(String? value) {
  return value == null || value.trim().isEmpty
      ? 'This field is required.'
      : null;
}

String? _emailValidator(String? value) {
  final requiredError = _requiredValidator(value);
  if (requiredError != null) return requiredError;
  final email = value!.trim();
  return RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(email)
      ? null
      : 'Enter a valid email address.';
}

String? _websiteValidator(String? value) {
  final text = value?.trim() ?? '';
  if (text.isEmpty) return null;
  return Uri.tryParse(text)?.hasScheme == true
      ? null
      : 'Use a full website URL, for example https://example.org.';
}

String? _panValidator(String? value) {
  final text = value?.trim().toUpperCase() ?? '';
  if (text.isEmpty) return null;
  return RegExp(r'^[A-Z]{5}[0-9]{4}[A-Z]$').hasMatch(text)
      ? null
      : 'Enter a valid 10-character PAN.';
}
