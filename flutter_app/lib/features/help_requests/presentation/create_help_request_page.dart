import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/reliability/mobile_reliability.dart';
import '../../../core/theme/app_theme.dart';
import '../data/help_request_repository.dart';

class CreateHelpRequestPage extends ConsumerStatefulWidget {
  const CreateHelpRequestPage({super.key});

  @override
  ConsumerState<CreateHelpRequestPage> createState() =>
      _CreateHelpRequestPageState();
}

class _CreateHelpRequestPageState extends ConsumerState<CreateHelpRequestPage> {
  final _formKey = GlobalKey<FormState>();
  final _fullNameController = TextEditingController();
  final _relationshipController = TextEditingController();
  final _phoneController = TextEditingController();
  final _cityController = TextEditingController();
  final _stateController = TextEditingController();
  final _pincodeController = TextEditingController();
  final _titleController = TextEditingController();
  final _reasonController = TextEditingController();
  final _amountController = TextEditingController();
  final _businessTypeController = TextEditingController();
  final _businessPlanController = TextEditingController();
  final _equipmentController = TextEditingController();
  final _incomeController = TextEditingController();
  final _skillsController = TextEditingController();

  String _category = 'OTHER';
  bool _isUrgent = false;
  bool _beneficiaryConsent = false;
  bool _saving = false;
  bool _draftRestored = false;
  String? _error;
  Timer? _draftTimer;

  bool get _needsBusinessDetails =>
      _category == 'BUSINESS' || _category == 'LIVELIHOOD';

  @override
  void initState() {
    super.initState();
    for (final controller in [
      _fullNameController,
      _relationshipController,
      _phoneController,
      _cityController,
      _stateController,
      _pincodeController,
      _titleController,
      _reasonController,
      _amountController,
      _businessTypeController,
      _businessPlanController,
      _equipmentController,
      _incomeController,
      _skillsController,
    ]) {
      controller.addListener(_queueDraftSave);
    }
    Future<void>.microtask(_restoreDraft);
  }

  @override
  void dispose() {
    _draftTimer?.cancel();
    _fullNameController.dispose();
    _relationshipController.dispose();
    _phoneController.dispose();
    _cityController.dispose();
    _stateController.dispose();
    _pincodeController.dispose();
    _titleController.dispose();
    _reasonController.dispose();
    _amountController.dispose();
    _businessTypeController.dispose();
    _businessPlanController.dispose();
    _equipmentController.dispose();
    _incomeController.dispose();
    _skillsController.dispose();
    super.dispose();
  }

  void _queueDraftSave() {
    _draftTimer?.cancel();
    _draftTimer = Timer(const Duration(milliseconds: 450), () {
      unawaited(_persistDraft());
    });
  }

  Map<String, dynamic> _draftPayload() => {
        'full_name': _fullNameController.text,
        'beneficiary_relationship': _relationshipController.text,
        'phone_number': _phoneController.text,
        'city': _cityController.text,
        'state': _stateController.text,
        'pincode': _pincodeController.text,
        'category': _category,
        'title': _titleController.text,
        'reason': _reasonController.text,
        'required_amount': _amountController.text,
        'is_urgent': _isUrgent,
        'beneficiary_consent': _beneficiaryConsent,
        'business_type': _businessTypeController.text,
        'business_plan': _businessPlanController.text,
        'equipment_needed': _equipmentController.text,
        'beneficiary_skills': _skillsController.text,
        'expected_monthly_income': _incomeController.text,
      };

  Future<void> _persistDraft() async {
    final draft = _draftPayload();
    if (draft.values.every(
      (value) => value == null || '$value'.trim().isEmpty || value == false,
    )) {
      return;
    }
    await ref.read(mobileDraftStoreProvider).save('help_request', draft);
  }

  Future<void> _restoreDraft() async {
    final draft = await ref.read(mobileDraftStoreProvider).read('help_request');
    if (!mounted || draft == null) return;
    void setText(TextEditingController controller, String key) {
      controller.text = '${draft[key] ?? ''}';
    }

    setText(_fullNameController, 'full_name');
    setText(_relationshipController, 'beneficiary_relationship');
    setText(_phoneController, 'phone_number');
    setText(_cityController, 'city');
    setText(_stateController, 'state');
    setText(_pincodeController, 'pincode');
    setText(_titleController, 'title');
    setText(_reasonController, 'reason');
    setText(_amountController, 'required_amount');
    setText(_businessTypeController, 'business_type');
    setText(_businessPlanController, 'business_plan');
    setText(_equipmentController, 'equipment_needed');
    setText(_incomeController, 'expected_monthly_income');
    setText(_skillsController, 'beneficiary_skills');
    setState(() {
      _category = '${draft['category'] ?? 'OTHER'}';
      _isUrgent = draft['is_urgent'] == true;
      _beneficiaryConsent = draft['beneficiary_consent'] == true;
      _draftRestored = true;
    });
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    if (_needsBusinessDetails && !_beneficiaryConsent) {
      setState(() {
        _error = 'Beneficiary consent is required for this category.';
      });
      return;
    }

    setState(() {
      _saving = true;
      _error = null;
    });

    final payload = <String, dynamic>{
      'full_name': _fullNameController.text.trim(),
      'beneficiary_relationship': _relationshipController.text.trim(),
      'phone_number': _phoneController.text.trim(),
      'city': _cityController.text.trim(),
      'state': _stateController.text.trim(),
      'pincode': _pincodeController.text.trim(),
      'category': _category,
      'title': _titleController.text.trim(),
      'reason': _reasonController.text.trim(),
      'required_amount': double.parse(_amountController.text.trim()),
      'is_urgent': _isUrgent,
      'beneficiary_consent': _beneficiaryConsent,
      'business_type': _businessTypeController.text.trim(),
      'business_plan': _businessPlanController.text.trim(),
      'equipment_needed': _equipmentController.text.trim(),
      'beneficiary_skills': _skillsController.text.trim(),
      'expected_monthly_income': _incomeController.text.trim().isEmpty
          ? null
          : double.parse(_incomeController.text.trim()),
    };

    try {
      await ref.read(helpRequestRepositoryProvider).createRequest(payload);
      await ref.read(mobileDraftStoreProvider).clear('help_request');
      if (!mounted) return;
      context.go('/user/help-requests');
    } on HelpRequestFailure catch (error) {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = error.message;
      });
    } on FormatException {
      if (!mounted) return;
      setState(() {
        _saving = false;
        _error = 'Enter valid numeric amounts.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Create help request')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 900),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        const Icon(
                          Icons.assignment_outlined,
                          size: 48,
                          color: AppTheme.primary,
                        ),
                        const SizedBox(height: 14),
                        Text(
                          'Request support with clarity',
                          style: Theme.of(context).textTheme.headlineMedium
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Add accurate beneficiary details and explain what support is needed. SuperAdmin approval is required before the request becomes public.',
                          style: Theme.of(context).textTheme.bodyLarge
                              ?.copyWith(
                                color: Colors.blueGrey.shade700,
                                height: 1.5,
                              ),
                        ),
                        const SizedBox(height: 24),
                        if (_error != null) ...[
                          _ErrorBanner(message: _error!),
                          const SizedBox(height: 18),
                        ],
                        if (_draftRestored) ...[
                          const _DraftBanner(),
                          const SizedBox(height: 18),
                        ],
                        _SectionTitle(title: 'Beneficiary details'),
                        const SizedBox(height: 12),
                        _ResponsiveFields(
                          children: [
                            _textField(
                              controller: _fullNameController,
                              label: 'Full name',
                              icon: Icons.person_outline,
                            ),
                            _textField(
                              controller: _relationshipController,
                              label: 'Relationship to beneficiary',
                              hint: 'Self, mother, neighbour',
                              icon: Icons.people_outline,
                            ),
                            _textField(
                              controller: _phoneController,
                              label: 'Phone number',
                              keyboardType: TextInputType.phone,
                              icon: Icons.phone_outlined,
                            ),
                            _textField(
                              controller: _cityController,
                              label: 'City',
                              icon: Icons.location_city_outlined,
                            ),
                            _textField(
                              controller: _stateController,
                              label: 'State',
                              icon: Icons.map_outlined,
                            ),
                            _textField(
                              controller: _pincodeController,
                              label: 'Pincode',
                              keyboardType: TextInputType.number,
                              icon: Icons.pin_drop_outlined,
                            ),
                          ],
                        ),
                        const SizedBox(height: 24),
                        _SectionTitle(title: 'Request details'),
                        const SizedBox(height: 12),
                        _ResponsiveFields(
                          children: [
                            DropdownButtonFormField<String>(
                              initialValue: _category,
                              decoration: const InputDecoration(
                                labelText: 'Category',
                                prefixIcon: Icon(Icons.category_outlined),
                              ),
                              items: const [
                                DropdownMenuItem(
                                  value: 'FOOD',
                                  child: Text('Food'),
                                ),
                                DropdownMenuItem(
                                  value: 'MEDICAL',
                                  child: Text('Medical'),
                                ),
                                DropdownMenuItem(
                                  value: 'EDUCATION',
                                  child: Text('Education'),
                                ),
                                DropdownMenuItem(
                                  value: 'EMERGENCY',
                                  child: Text('Emergency'),
                                ),
                                DropdownMenuItem(
                                  value: 'SHELTER',
                                  child: Text('Shelter'),
                                ),
                                DropdownMenuItem(
                                  value: 'BUSINESS',
                                  child: Text('Small business'),
                                ),
                                DropdownMenuItem(
                                  value: 'LIVELIHOOD',
                                  child: Text('Livelihood & self-reliance'),
                                ),
                                DropdownMenuItem(
                                  value: 'OTHER',
                                  child: Text('Other'),
                                ),
                              ],
                              onChanged: (value) {
                                if (value != null) {
                                  setState(() => _category = value);
                                  _queueDraftSave();
                                }
                              },
                            ),
                            _textField(
                              controller: _amountController,
                              label: 'Required amount',
                              keyboardType:
                                  const TextInputType.numberWithOptions(
                                    decimal: true,
                                  ),
                              icon: Icons.currency_rupee,
                              validator: _amountValidator,
                            ),
                          ],
                        ),
                        const SizedBox(height: 14),
                        _textField(
                          controller: _titleController,
                          label: 'Request title',
                          icon: Icons.title,
                        ),
                        const SizedBox(height: 14),
                        _textField(
                          controller: _reasonController,
                          label: 'Reason for help',
                          maxLines: 5,
                          icon: Icons.notes_outlined,
                        ),
                        if (_needsBusinessDetails) ...[
                          const SizedBox(height: 20),
                          _BusinessDetails(
                            businessTypeController: _businessTypeController,
                            businessPlanController: _businessPlanController,
                            equipmentController: _equipmentController,
                            incomeController: _incomeController,
                            skillsController: _skillsController,
                            consent: _beneficiaryConsent,
                            onConsentChanged: (value) {
                              setState(() => _beneficiaryConsent = value);
                              _queueDraftSave();
                            },
                          ),
                        ],
                        const SizedBox(height: 18),
                        CheckboxListTile(
                          value: _isUrgent,
                          onChanged: (value) {
                            setState(() => _isUrgent = value ?? false);
                            _queueDraftSave();
                          },
                          contentPadding: EdgeInsets.zero,
                          controlAffinity: ListTileControlAffinity.leading,
                          title: const Text(
                            'Mark this request as urgent',
                            style: TextStyle(fontWeight: FontWeight.w700),
                          ),
                        ),
                        const SizedBox(height: 18),
                        FilledButton.icon(
                          onPressed: _saving ? null : _submit,
                          icon: _saving
                              ? const SizedBox(
                                  width: 18,
                                  height: 18,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                )
                              : const Icon(Icons.send_outlined),
                          label: Text(
                            _saving ? 'Creating...' : 'Create request',
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _textField({
    required TextEditingController controller,
    required String label,
    IconData? icon,
    String? hint,
    TextInputType? keyboardType,
    int maxLines = 1,
    String? Function(String?)? validator,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      maxLines: maxLines,
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        prefixIcon: maxLines == 1 && icon != null ? Icon(icon) : null,
        alignLabelWithHint: maxLines > 1,
      ),
      validator:
          validator ??
          (value) => value == null || value.trim().isEmpty
              ? 'Enter $label'.toLowerCase()
              : null,
    );
  }

  String? _amountValidator(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'Enter required amount';
    }
    final amount = double.tryParse(value.trim());
    if (amount == null || amount <= 0) {
      return 'Enter an amount greater than zero';
    }
    if (amount > 10000000) {
      return 'Amount is too high for one request';
    }
    return null;
  }
}

class _BusinessDetails extends StatelessWidget {
  const _BusinessDetails({
    required this.businessTypeController,
    required this.businessPlanController,
    required this.equipmentController,
    required this.incomeController,
    required this.skillsController,
    required this.consent,
    required this.onConsentChanged,
  });

  final TextEditingController businessTypeController;
  final TextEditingController businessPlanController;
  final TextEditingController equipmentController;
  final TextEditingController incomeController;
  final TextEditingController skillsController;
  final bool consent;
  final ValueChanged<bool> onConsentChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.teal.shade50,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: Colors.teal.shade100),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Business and self-reliance details',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.w800,
              color: Colors.teal.shade900,
            ),
          ),
          const SizedBox(height: 12),
          _BusinessFields(
            businessTypeController: businessTypeController,
            equipmentController: equipmentController,
            incomeController: incomeController,
            skillsController: skillsController,
          ),
          const SizedBox(height: 12),
          TextFormField(
            controller: businessPlanController,
            maxLines: 4,
            decoration: const InputDecoration(
              labelText: 'Business or livelihood plan',
              hintText: 'Explain the plan, costs, and self-reliance outcome.',
              alignLabelWithHint: true,
            ),
            validator: (value) => value == null || value.trim().isEmpty
                ? 'Enter the business or livelihood plan'
                : null,
          ),
          const SizedBox(height: 8),
          CheckboxListTile(
            value: consent,
            onChanged: (value) => onConsentChanged(value ?? false),
            contentPadding: EdgeInsets.zero,
            controlAffinity: ListTileControlAffinity.leading,
            title: Text(
              'I confirm the beneficiary consented to this request and document verification.',
              style: TextStyle(color: Colors.teal.shade900),
            ),
          ),
        ],
      ),
    );
  }
}

class _BusinessFields extends StatelessWidget {
  const _BusinessFields({
    required this.businessTypeController,
    required this.equipmentController,
    required this.incomeController,
    required this.skillsController,
  });

  final TextEditingController businessTypeController;
  final TextEditingController equipmentController;
  final TextEditingController incomeController;
  final TextEditingController skillsController;

  @override
  Widget build(BuildContext context) {
    final fields = [
      _businessField(businessTypeController, 'Business or livelihood type'),
      _businessField(equipmentController, 'Equipment or support needed'),
      _businessField(
        incomeController,
        'Expected monthly income',
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        validator: (value) {
          if (value == null || value.trim().isEmpty) {
            return 'Enter expected income';
          }
          return double.tryParse(value.trim()) == null
              ? 'Enter a valid income amount'
              : null;
        },
      ),
      _businessField(skillsController, 'Beneficiary skills'),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 650 ? 2 : 1;
        final width = (constraints.maxWidth - (columns - 1) * 12) / columns;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final field in fields) SizedBox(width: width, child: field),
          ],
        );
      },
    );
  }

  Widget _businessField(
    TextEditingController controller,
    String label, {
    TextInputType? keyboardType,
    String? Function(String?)? validator,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      decoration: InputDecoration(labelText: label),
      validator:
          validator ??
          (value) => value == null || value.trim().isEmpty
              ? 'Enter ${label.toLowerCase()}'
              : null,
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
        final columns = constraints.maxWidth >= 650 ? 2 : 1;
        final width = (constraints.maxWidth - (columns - 1) * 14) / columns;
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

class _SectionTitle extends StatelessWidget {
  const _SectionTitle({required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    return Text(
      title,
      style: Theme.of(
        context,
      ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
    );
  }
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.red.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.red.shade200),
      ),
      child: Text(message, style: TextStyle(color: Colors.red.shade800)),
    );
  }
}

class _DraftBanner extends StatelessWidget {
  const _DraftBanner();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.blue.shade50,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.blue.shade200),
      ),
      child: const Text(
        'Your saved draft was restored. It remains on this device until the request is submitted.',
      ),
    );
  }
}
