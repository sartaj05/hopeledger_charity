from django.contrib.auth.hashers import check_password
from django.db.models import Q
from rest_framework import serializers

from .models import User, generate_charity_registration_number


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
        )
        read_only_fields = ("id",)

    def validate_role(self, value):
        if value == User.UserRole.SUPERADMIN:
            raise serializers.ValidationError(
                "SuperAdmin account cannot be created from public registration."
            )
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        confirm_password = attrs.pop("confirm_password", None)

        if password != confirm_password:
            raise serializers.ValidationError(
                {"confirm_password": "Password and confirm password do not match."}
            )

        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        role = validated_data.get("role", User.UserRole.NORMAL_USER)

        user = User(**validated_data)
        user.set_password(password)

        if role == User.UserRole.CHARITY:
            user.is_verified = False
            user.is_active = False
            user.charity_registration_number = generate_charity_registration_number()

        elif role == User.UserRole.NORMAL_USER:
            user.is_verified = True
            user.is_active = True

        user.save()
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

        if not user.is_active:
            raise serializers.ValidationError(
                {
                    "message": "This account is inactive. Please contact support.",
                }
            )

        attrs["user"] = user
        return attrs

class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "phone_number",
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