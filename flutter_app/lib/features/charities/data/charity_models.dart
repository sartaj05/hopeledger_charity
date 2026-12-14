class CharitySummary {
  const CharitySummary({
    required this.id,
    required this.organizationName,
    required this.registrationNumber,
    required this.city,
    required this.state,
    required this.mission,
    required this.website,
    required this.logo,
    required this.verificationStatus,
    required this.isVerified,
    required this.isBlocked,
    required this.totalReceivedAmount,
    required this.createdAt,
    required this.isSaved,
    required this.isFavorite,
  });

  factory CharitySummary.fromJson(Map<String, dynamic> json) {
    return CharitySummary(
      id: _asInt(json['id']),
      organizationName: _asString(json['organization_name']),
      registrationNumber: _asString(json['registration_number']),
      city: _asString(json['city']),
      state: _asString(json['state']),
      mission: _asString(json['mission']),
      website: _asString(json['website']),
      logo: _nullableString(json['logo']),
      verificationStatus: _asString(json['verification_status']),
      isVerified: _asBool(json['is_verified']),
      isBlocked: _asBool(json['is_blocked']),
      totalReceivedAmount: _asDouble(json['total_received_amount']),
      createdAt: _asDateTime(json['created_at']),
      isSaved: _asBool(json['is_saved']),
      isFavorite: _asBool(json['is_favorite']),
    );
  }

  final int id;
  final String organizationName;
  final String registrationNumber;
  final String city;
  final String state;
  final String mission;
  final String website;
  final String? logo;
  final String verificationStatus;
  final bool isVerified;
  final bool isBlocked;
  final double totalReceivedAmount;
  final DateTime? createdAt;
  final bool isSaved;
  final bool isFavorite;

  String get locationLabel {
    final parts = [city, state].where((value) => value.trim().isNotEmpty);
    return parts.isEmpty ? 'Location not provided' : parts.join(', ');
  }

  String get initials {
    final words = organizationName
        .trim()
        .split(RegExp(r'\s+'))
        .where((word) => word.isNotEmpty)
        .toList();
    if (words.isEmpty) return 'HL';
    if (words.length == 1) {
      final length = words.first.length >= 2 ? 2 : 1;
      return words.first.substring(0, length).toUpperCase();
    }
    return '${words.first[0]}${words[1][0]}'.toUpperCase();
  }
}

class CharityPageData {
  const CharityPageData({
    required this.charities,
    required this.totalCount,
    required this.hasNext,
    required this.hasPrevious,
  });

  factory CharityPageData.fromJson(Object? value) {
    final data = _asMap(value);
    final results = data['results'];
    final charities = results is List
        ? results.map((item) => CharitySummary.fromJson(_asMap(item))).toList()
        : <CharitySummary>[];
    return CharityPageData(
      charities: charities,
      totalCount: _asInt(data['count']),
      hasNext: data['next'] != null,
      hasPrevious: data['previous'] != null,
    );
  }

  final List<CharitySummary> charities;
  final int totalCount;
  final bool hasNext;
  final bool hasPrevious;
}

class SavedCharity {
  const SavedCharity({
    required this.id,
    required this.charity,
    required this.isFavorite,
    required this.createdAt,
  });

  factory SavedCharity.fromJson(Map<String, dynamic> json) {
    return SavedCharity(
      id: _asInt(json['id']),
      charity: CharitySummary.fromJson(_asMap(json['charity'])),
      isFavorite: _asBool(json['is_favorite']),
      createdAt: _asDateTime(json['created_at']),
    );
  }

  final int id;
  final CharitySummary charity;
  final bool isFavorite;
  final DateTime? createdAt;
}

class CharityProfile {
  const CharityProfile({
    required this.id,
    required this.organizationName,
    required this.registrationNumber,
    required this.panNumber,
    required this.ngoDarpanId,
    required this.taxApprovalNumber,
    required this.contactPersonName,
    required this.contactEmail,
    required this.contactPhone,
    required this.address,
    required this.city,
    required this.state,
    required this.pincode,
    required this.mission,
    required this.website,
    required this.certificateDownloadUrl,
    required this.verificationStatus,
    required this.isVerified,
    required this.isBlocked,
    required this.approvedAt,
    required this.rejectionReason,
    required this.totalReceivedAmount,
    required this.createdAt,
    required this.updatedAt,
  });

  factory CharityProfile.fromJson(Map<String, dynamic> json) {
    return CharityProfile(
      id: _asInt(json['id']),
      organizationName: _asString(json['organization_name']),
      registrationNumber: _asString(json['registration_number']),
      panNumber: _nullableString(json['pan_number']),
      ngoDarpanId: _nullableString(json['ngo_darpan_id']),
      taxApprovalNumber: _nullableString(json['tax_approval_number']),
      contactPersonName: _asString(json['contact_person_name']),
      contactEmail: _asString(json['contact_email']),
      contactPhone: _asString(json['contact_phone']),
      address: _asString(json['address']),
      city: _asString(json['city']),
      state: _asString(json['state']),
      pincode: _asString(json['pincode']),
      mission: _asString(json['mission']),
      website: _asString(json['website']),
      certificateDownloadUrl: _nullableString(json['certificate_download_url']),
      verificationStatus: _asString(
        json['verification_status'],
        fallback: 'PENDING',
      ),
      isVerified: _asBool(json['is_verified']),
      isBlocked: _asBool(json['is_blocked']),
      approvedAt: _asDateTime(json['approved_at']),
      rejectionReason: _nullableString(json['rejection_reason']),
      totalReceivedAmount: _asDouble(json['total_received_amount']),
      createdAt: _asDateTime(json['created_at']),
      updatedAt: _asDateTime(json['updated_at']),
    );
  }

  final int id;
  final String organizationName;
  final String registrationNumber;
  final String? panNumber;
  final String? ngoDarpanId;
  final String? taxApprovalNumber;
  final String contactPersonName;
  final String contactEmail;
  final String contactPhone;
  final String address;
  final String city;
  final String state;
  final String pincode;
  final String mission;
  final String website;
  final String? certificateDownloadUrl;
  final String verificationStatus;
  final bool isVerified;
  final bool isBlocked;
  final DateTime? approvedAt;
  final String? rejectionReason;
  final double totalReceivedAmount;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  bool get canReceiveDonations =>
      verificationStatus == 'APPROVED' && isVerified && !isBlocked;
}

class CharityVerificationDocument {
  const CharityVerificationDocument({
    required this.id,
    required this.charityId,
    required this.documentType,
    required this.title,
    required this.downloadUrl,
    required this.uploadedBy,
    required this.reviewStatus,
    required this.reviewedBy,
    required this.reviewedAt,
    required this.rejectionReason,
    required this.createdAt,
    required this.updatedAt,
  });

  factory CharityVerificationDocument.fromJson(Map<String, dynamic> json) {
    return CharityVerificationDocument(
      id: _asInt(json['id']),
      charityId: _asInt(json['charity']),
      documentType: _asString(json['document_type'], fallback: 'OTHER'),
      title: _asString(json['title'], fallback: 'Verification document'),
      downloadUrl: _nullableString(json['download_url']),
      uploadedBy: _asNullableInt(json['uploaded_by']),
      reviewStatus: _asString(json['review_status'], fallback: 'PENDING'),
      reviewedBy: _asNullableInt(json['reviewed_by']),
      reviewedAt: _asDateTime(json['reviewed_at']),
      rejectionReason: _nullableString(json['rejection_reason']),
      createdAt: _asDateTime(json['created_at']),
      updatedAt: _asDateTime(json['updated_at']),
    );
  }

  final int id;
  final int charityId;
  final String documentType;
  final String title;
  final String? downloadUrl;
  final int? uploadedBy;
  final String reviewStatus;
  final int? reviewedBy;
  final DateTime? reviewedAt;
  final String? rejectionReason;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  String get documentTypeLabel {
    switch (documentType) {
      case 'REGISTRATION_CERTIFICATE':
        return 'Registration certificate';
      case 'PAN_CARD':
        return 'PAN card';
      case 'NGO_DARPAN':
        return 'NGO Darpan';
      case 'TAX_APPROVAL':
        return 'Tax approval';
      case 'BANK_PROOF':
        return 'Bank proof';
      default:
        return 'Other';
    }
  }
}

int _asInt(Object? value) => int.tryParse('$value') ?? 0;

int? _asNullableInt(Object? value) {
  final text = value?.toString().trim();
  if (text == null || text.isEmpty || text == 'null') return null;
  return int.tryParse(text);
}

double _asDouble(Object? value) => double.tryParse('$value') ?? 0;

String _asString(Object? value, {String fallback = ''}) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty || text == 'null' ? fallback : text;
}

String? _nullableString(Object? value) {
  final text = _asString(value);
  return text.isEmpty || text == 'null' ? null : text;
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  return '$value'.toLowerCase() == 'true';
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}

DateTime? _asDateTime(Object? value) {
  final text = _asString(value);
  return DateTime.tryParse(text);
}
