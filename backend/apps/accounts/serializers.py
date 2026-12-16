import re

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from apps.common.file_validation import validate_image_file

from .models import (
    DataRightsRequest,
    LegalDocument,
    User,
    generate_charity_registration_number,
)


from django.db import transaction
from django.db.models import Q
from rest_framework import serializers

from .models import User, UserMFAChallenge, generate_charity_registration_number


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={"input_type": "password"},
    )
    confirm_password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={"input_type": "password"},
    )

    # Charity organization fields, required only when role = CHARITY
    organization_name = serializers.CharField(required=False, allow_blank=True)
    organization_registration_number = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    organization_pan_number = serializers.CharField(required=False, allow_blank=True)
    ngo_darpan_id = serializers.CharField(required=False, allow_blank=True)
    tax_approval_number = serializers.CharField(required=False, allow_blank=True)
    contact_person_name = serializers.CharField(required=False, allow_blank=True)
    contact_email = serializers.EmailField(required=False, allow_blank=True)
    contact_phone = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    state = serializers.CharField(required=False, allow_blank=True)
    pincode = serializers.CharField(required=False, allow_blank=True)
    mission = serializers.CharField(required=False, allow_blank=True)
    website = serializers.URLField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "phone_number",
            "role",
            "password",
            "confirm_password",
            "organization_name",
            "organization_registration_number",
            "organization_pan_number",
            "ngo_darpan_id",
            "tax_approval_number",
            "contact_person_name",
            "contact_email",
            "contact_phone",
            "address",
            "city",
            "state",
            "pincode",
            "mission",
            "website",
        )
        read_only_fields = ("id",)

    @staticmethod
    def normalize_indian_phone(value):
        normalized = re.sub(r"[\s()-]", "", value or "")

        if normalized.startswith("+91"):
            normalized = normalized[3:]
        elif normalized.startswith("91") and len(normalized) == 12:
            normalized = normalized[2:]

        if not re.fullmatch(r"[6-9]\d{9}", normalized):
            raise serializers.ValidationError(
                "Enter a valid Indian mobile number with 10 digits starting from 6 to 9."
            )

        return normalized

    def validate_phone_number(self, value):
        if not value:
            return value

        return self.normalize_indian_phone(value)

    def validate_contact_phone(self, value):
        return self.normalize_indian_phone(value)

    def validate_organization_pan_number(self, value):
        value = value.strip().upper()
        if value and not re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", value):
            raise serializers.ValidationError("Enter a valid 10-character PAN.")
        return value

    def validate_role(self, value):
        if value not in {
            User.UserRole.NORMAL_USER,
            User.UserRole.CHARITY,
        }:
            raise serializers.ValidationError(
                "Only normal user and charity accounts can be created from public registration."
            )
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        confirm_password = attrs.pop("confirm_password", None)

        if password != confirm_password:
            raise serializers.ValidationError(
                {"confirm_password": "Password and confirm password do not match."}
            )

        role = attrs.get("role", User.UserRole.NORMAL_USER)

        if role == User.UserRole.CHARITY:
            required_fields = {
                "organization_name": "Organization name is required.",
                "organization_registration_number": "Government/NGO registration number is required.",
                "contact_person_name": "Contact person name is required.",
                "contact_email": "Contact email is required.",
                "contact_phone": "Contact phone is required.",
                "address": "Address is required.",
                "city": "City is required.",
                "state": "State is required.",
                "pincode": "Pincode is required.",
                "mission": "Mission/work description is required.",
            }

            errors = {}

            for field, message in required_fields.items():
                value = attrs.get(field)
                if not value or not str(value).strip():
                    errors[field] = message

            if errors:
                raise serializers.ValidationError(errors)

            from apps.charities.models import CharityOrganization

            registration_number = attrs.get("organization_registration_number", "").strip()

            if CharityOrganization.objects.filter(
                registration_number__iexact=registration_number
            ).exists():
                raise serializers.ValidationError(
                    {
                        "organization_registration_number": "A charity with this registration number already exists."
                    }
                )

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        from apps.charities.models import CharityOrganization

        password = validated_data.pop("password")
        role = validated_data.get("role", User.UserRole.NORMAL_USER)

        organization_name = validated_data.pop("organization_name", "")
        organization_registration_number = validated_data.pop(
            "organization_registration_number", ""
        )
        organization_pan_number = validated_data.pop("organization_pan_number", "")
        ngo_darpan_id = validated_data.pop("ngo_darpan_id", "")
        tax_approval_number = validated_data.pop("tax_approval_number", "")
        contact_person_name = validated_data.pop("contact_person_name", "")
        contact_email = validated_data.pop("contact_email", "")
        contact_phone = validated_data.pop("contact_phone", "")
        address = validated_data.pop("address", "")
        city = validated_data.pop("city", "")
        state = validated_data.pop("state", "")
        pincode = validated_data.pop("pincode", "")
        mission = validated_data.pop("mission", "")
        website = validated_data.pop("website", "")

        user = User(**validated_data)
        user.set_password(password)

        if role == User.UserRole.CHARITY:
            user.is_verified = False
            user.is_active = False
            user.charity_registration_number = generate_charity_registration_number()

        elif role == User.UserRole.NORMAL_USER:
            user.is_verified = not settings.EMAIL_VERIFICATION_REQUIRED
            user.is_active = True

        user.save()

        if role == User.UserRole.CHARITY:
            CharityOrganization.objects.create(
                user=user,
                organization_name=organization_name.strip(),
                registration_number=organization_registration_number.strip(),
                pan_number=organization_pan_number.strip().upper() or None,
                ngo_darpan_id=ngo_darpan_id.strip() or None,
                tax_approval_number=tax_approval_number.strip() or None,
                contact_person_name=contact_person_name.strip(),
                contact_email=contact_email.strip(),
                contact_phone=contact_phone.strip(),
                address=address.strip(),
                city=city.strip(),
                state=state.strip(),
                pincode=pincode.strip(),
                mission=mission.strip(),
                website=website.strip() or None,
                verification_status=CharityOrganization.VerificationStatus.PENDING,
                is_verified=False,
                is_blocked=False,
            )

        return user

class LoginSerializer(serializers.Serializer):
    login = serializers.CharField()
    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )

    def validate(self, attrs):
        login = attrs.get("login")
        password = attrs.get("password")

        user = User.objects.filter(
            Q(email__iexact=login) | Q(username__iexact=login)
        ).first()

        if not user:
            raise serializers.ValidationError(
                {
                    "message": "Invalid username/email or password.",
                }
            )

        if not user.check_password(password):
            raise serializers.ValidationError(
                {
                    "message": "Invalid username/email or password.",
                }
            )

        if user.is_blocked:
            raise serializers.ValidationError(
                {
                    "message": "This account has been blocked.",
                }
            )

        if user.role == User.UserRole.CHARITY:
            if not user.is_verified or not user.is_active:
                raise serializers.ValidationError(
                    {
                        "message": "Your charity account is not approved by SuperAdmin.",
                        "status": "PENDING",
                        "charity_registration_number": user.charity_registration_number,
                        "can_login": False,
                    }
                )

        if (
            settings.EMAIL_VERIFICATION_REQUIRED
            and user.role == User.UserRole.NORMAL_USER
            and not user.is_verified
        ):
            raise serializers.ValidationError(
                {"message": "Please verify your email address before logging in."}
            )

        if not user.is_active:
            raise serializers.ValidationError(
                {
                    "message": "This account is inactive. Please contact support.",
                }
            )

        attrs["user"] = user
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        return attrs


class EmailVerificationRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class EmailVerificationConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Your current password is incorrect."}
            )
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError(
                {"new_password": "Choose a password different from your current one."}
            )
        try:
            validate_password(attrs["new_password"], user=user)
        except Exception as error:
            raise serializers.ValidationError({"new_password": list(error.messages)})
        return attrs


class PhoneOtpRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(required=False, allow_blank=True)
    delivery_method = serializers.ChoiceField(
        choices=("SMS", "EMAIL"),
        required=False,
        default="SMS",
    )

    def validate_phone_number(self, value):
        return RegisterSerializer.normalize_indian_phone(value)


class PhoneOtpVerifySerializer(serializers.Serializer):
    code = serializers.RegexField(regex=r"^\d{6}$")


class AdminMFARequestSerializer(serializers.Serializer):
    purpose = serializers.CharField(required=False, max_length=80, allow_blank=True)


class AdminMFAVerifySerializer(serializers.Serializer):
    code = serializers.RegexField(regex=r"^\d{6}$")


class UserTwoFactorRequestSerializer(serializers.Serializer):
    purpose = serializers.ChoiceField(
        choices=(
            UserMFAChallenge.Purpose.ENABLE,
            UserMFAChallenge.Purpose.DISABLE,
        )
    )


class UserTwoFactorVerifySerializer(serializers.Serializer):
    challenge_token = serializers.CharField(min_length=20, max_length=128)
    code = serializers.RegexField(regex=r"^\d{6}$", required=False, allow_blank=True)
    backup_code = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=32,
        write_only=True,
    )
    current_password = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
    )

    def validate(self, attrs):
        if not attrs.get("code") and not attrs.get("backup_code"):
            raise serializers.ValidationError(
                {"code": "Provide the six-digit code or a backup code."}
            )
        if attrs.get("code") and attrs.get("backup_code"):
            raise serializers.ValidationError(
                {"code": "Use either the six-digit code or a backup code, not both."}
            )
        return attrs


class UserBackupCodeRotateSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)


class UserSessionRevokeAllSerializer(serializers.Serializer):
    include_current = serializers.BooleanField(required=False, default=False)


class AccountRecoveryRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class AccountRecoveryConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(min_length=40, max_length=128)
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        return attrs


class WebAuthnRegistrationOptionsSerializer(serializers.Serializer):
    device_name = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=120,
    )


class WebAuthnRegistrationVerifySerializer(serializers.Serializer):
    ceremony_token = serializers.CharField(min_length=20, max_length=128)
    credential = serializers.JSONField()
    device_name = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=120,
    )


class WebAuthnAuthenticationOptionsSerializer(serializers.Serializer):
    login = serializers.CharField(max_length=254)


class WebAuthnAuthenticationVerifySerializer(serializers.Serializer):
    ceremony_token = serializers.CharField(min_length=20, max_length=128)
    credential = serializers.JSONField()


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "phone_number",
            "phone_verified",
            "role",
            "charity_registration_number",
            "is_verified",
            "is_blocked",
            "profile_image",
            "address",
            "created_at",
        )
        read_only_fields = (
            "id",
            "email",
            "role",
            "charity_registration_number",
            "is_verified",
            "is_blocked",
            "created_at",
        )

    def validate_profile_image(self, value):
        try:
            validate_image_file(value, max_size_mb=2)
        except ValueError as error:
            raise serializers.ValidationError(str(error)) from error
        return value

    def validate_phone_number(self, value):
        if not value:
            return value
        return RegisterSerializer.normalize_indian_phone(value)

    def update(self, instance, validated_data):
        phone_number = validated_data.get("phone_number", instance.phone_number)
        if phone_number != instance.phone_number:
            validated_data["phone_verified"] = False
        return super().update(instance, validated_data)


class PrivacySettingsSerializer(serializers.Serializer):
    default_donation_anonymous = serializers.BooleanField(required=False)
    marketing_opt_in = serializers.BooleanField(required=False)
    accept_current_policy = serializers.BooleanField(
        required=False,
        write_only=True,
    )
    withdraw_marketing_consent = serializers.BooleanField(
        required=False,
        write_only=True,
    )
    privacy_policy_version = serializers.CharField(read_only=True)
    privacy_policy_accepted_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    def to_representation(self, instance):
        return {
            "default_donation_anonymous": instance.default_donation_anonymous,
            "marketing_opt_in": instance.marketing_opt_in,
            "privacy_policy_version": instance.privacy_policy_version,
            "privacy_policy_accepted_at": instance.privacy_policy_accepted_at,
        }

    def update(self, instance, validated_data):
        update_fields = []
        for field in ("default_donation_anonymous", "marketing_opt_in"):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
                update_fields.append(field)

        if validated_data.get("withdraw_marketing_consent"):
            instance.marketing_opt_in = False
            update_fields.append("marketing_opt_in")

        if validated_data.get("accept_current_policy"):
            instance.privacy_policy_version = settings.PRIVACY_POLICY_VERSION
            instance.privacy_policy_accepted_at = timezone.now()
            update_fields.extend(
                ["privacy_policy_version", "privacy_policy_accepted_at"]
            )

        if update_fields:
            instance.save(update_fields=[*update_fields, "updated_at"])
        return instance


class DataRightsRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataRightsRequest
        fields = (
            "id",
            "request_type",
            "details",
            "status",
            "resolution_notes",
            "resolved_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "status",
            "resolution_notes",
            "resolved_at",
            "created_at",
            "updated_at",
        )


class LegalDocumentSerializer(serializers.ModelSerializer):
    published_by_email = serializers.EmailField(
        source="published_by.email",
        read_only=True,
    )

    class Meta:
        model = LegalDocument
        fields = (
            "id",
            "slug",
            "version",
            "title",
            "summary",
            "sections",
            "status",
            "published_at",
            "published_by_email",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "status",
            "published_at",
            "published_by_email",
            "created_at",
            "updated_at",
        )

    def validate_sections(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Sections must be a list.")
        for section in value:
            if not isinstance(section, dict) or not section.get("heading") or not section.get("body"):
                raise serializers.ValidationError(
                    "Each section must include a heading and body."
                )
        return value

    def validate_details(self, value):
        return value.strip()
        
        
from rest_framework import serializers

from apps.accounts.models import User


class SuperAdminUserListSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "phone_number",
            "full_name",
            "role",
            "is_active",
            "is_verified",
            "is_blocked",
            "is_staff",
            "is_superuser",
            "charity_registration_number",
            "status_label",
            "created_at",
            "updated_at",
        )

    def get_full_name(self, obj) -> str:
        full_name = obj.get_full_name()
        return full_name if full_name else obj.username

    def get_status_label(self, obj) -> str:
        if obj.is_blocked:
            return "BLOCKED"

        if not obj.is_active:
            return "INACTIVE"

        if not obj.is_verified:
            return "PENDING"

        return "ACTIVE"


class SuperAdminUserDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()
    charity_profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "phone_number",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "is_active",
            "is_verified",
            "is_blocked",
            "is_staff",
            "is_superuser",
            "charity_registration_number",
            "status_label",
            "charity_profile",
            "date_joined",
            "last_login",
            "created_at",
            "updated_at",
        )

    def get_full_name(self, obj) -> str:
        full_name = obj.get_full_name()
        return full_name if full_name else obj.username

    def get_status_label(self, obj) -> str:
        if obj.is_blocked:
            return "BLOCKED"

        if not obj.is_active:
            return "INACTIVE"

        if not obj.is_verified:
            return "PENDING"

        return "ACTIVE"

    def get_charity_profile(self, obj) -> dict | None:
        charity = getattr(obj, "charity_profile", None)

        if not charity:
            return None

        return {
            "id": charity.id,
            "organization_name": charity.organization_name,
            "registration_number": charity.registration_number,
            "verification_status": charity.verification_status,
            "is_verified": charity.is_verified,
            "is_blocked": charity.is_blocked,
            "city": charity.city,
            "state": charity.state,
            "total_received_amount": charity.total_received_amount,
            "created_at": charity.created_at,
        }


class CharityRegistrationTrackSerializer(serializers.Serializer):
    message = serializers.CharField()
    found = serializers.BooleanField()
    registration_number = serializers.CharField(required=False, allow_null=True)
    approval_status = serializers.CharField(required=False)
    can_login = serializers.BooleanField(required=False)
