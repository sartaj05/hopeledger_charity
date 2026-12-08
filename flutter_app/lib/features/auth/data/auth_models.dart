class AuthUser {
  const AuthUser({
    required this.id,
    required this.username,
    required this.email,
    required this.role,
    required this.phoneNumber,
    required this.phoneVerified,
    required this.charityRegistrationNumber,
    required this.isVerified,
    required this.isBlocked,
    required this.profileImage,
    required this.address,
    required this.createdAt,
  });

  factory AuthUser.fromJson(Map<String, dynamic> json) {
    return AuthUser(
      id: int.tryParse('${json['id'] ?? 0}') ?? 0,
      username: '${json['username'] ?? ''}',
      email: '${json['email'] ?? ''}',
      role: '${json['role'] ?? 'NORMAL_USER'}',
      phoneNumber: _nullableString(json['phone_number']),
      phoneVerified: _asBool(json['phone_verified']),
      charityRegistrationNumber: _nullableString(
        json['charity_registration_number'],
      ),
      isVerified: _asBool(json['is_verified']),
      isBlocked: _asBool(json['is_blocked']),
      profileImage: _nullableString(json['profile_image']),
      address: _nullableString(json['address']),
      createdAt: DateTime.tryParse('${json['created_at'] ?? ''}'),
    );
  }

  final int id;
  final String username;
  final String email;
  final String role;
  final String? phoneNumber;
  final bool phoneVerified;
  final String? charityRegistrationNumber;
  final bool isVerified;
  final bool isBlocked;
  final String? profileImage;
  final String? address;
  final DateTime? createdAt;

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'username': username,
      'email': email,
      'role': role,
      'phone_number': phoneNumber,
      'phone_verified': phoneVerified,
      'charity_registration_number': charityRegistrationNumber,
      'is_verified': isVerified,
      'is_blocked': isBlocked,
      'profile_image': profileImage,
      'address': address,
      'created_at': createdAt?.toIso8601String(),
    };
  }

  String get displayName => username.isEmpty ? email : username;

  bool get isNormalUser => role == 'NORMAL_USER';
  bool get isCharity => role == 'CHARITY';
  bool get isSuperAdmin => role == 'SUPERADMIN';
  bool get isVerificationOfficer => role == 'VERIFICATION_OFFICER';
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  return value?.toString().toLowerCase() == 'true';
}

String? _nullableString(Object? value) {
  final text = value?.toString().trim();
  return text == null || text.isEmpty ? null : text;
}
