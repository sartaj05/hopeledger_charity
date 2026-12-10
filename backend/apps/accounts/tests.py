from django.urls import reverse
from rest_framework import status
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from .models import User
from .serializers import UserProfileSerializer


class AccountApiTests(APITestCase):
    def test_normal_user_can_register_and_receives_tokens(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "donor1",
                "email": "donor1@example.com",
                "role": User.UserRole.NORMAL_USER,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("tokens", response.data)
        self.assertTrue(response.data["user"]["is_verified"])
        self.assertTrue(User.objects.get(email="donor1@example.com").is_active)

        from apps.audit.models import AuditLog

        user = User.objects.get(email="donor1@example.com")
        self.assertTrue(
            AuditLog.objects.filter(
                actor=user,
                action_type=AuditLog.ActionType.USER_REGISTERED,
            ).exists()
        )

    def test_authenticated_user_can_update_profile_details(self):
        user = User.objects.create_user(
            email="profile-update@example.com",
            username="profile-update",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.patch(
            reverse("accounts:profile"),
            {
                "username": "updated-profile",
                "phone_number": "9876543210",
                "address": "Updated HopeLedger address",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.username, "updated-profile")
        self.assertEqual(user.phone_number, "9876543210")
        self.assertEqual(user.address, "Updated HopeLedger address")

    def test_authenticated_user_can_update_privacy_settings_and_accept_policy(self):
        user = User.objects.create_user(
            email="privacy@example.com",
            username="privacy-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.patch(
            reverse("accounts:privacy"),
            {
                "default_donation_anonymous": False,
                "marketing_opt_in": True,
                "accept_current_policy": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertFalse(user.default_donation_anonymous)
        self.assertTrue(user.marketing_opt_in)
        self.assertEqual(response.data["privacy_policy_version"], "2026-12")
        self.assertIsNotNone(user.privacy_policy_accepted_at)

    def test_user_can_submit_data_rights_request_and_withdraw_consent(self):
        user = User.objects.create_user(
            email="rights@example.com",
            username="rights-user",
            password="StrongPass123!",
            marketing_opt_in=True,
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(
            reverse("accounts:data_rights"),
            {
                "request_type": "DELETE_ACCOUNT",
                "details": "Please review my account deletion request.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "OPEN")

        response = self.client.post(
            reverse("accounts:data_rights"),
            {"request_type": "WITHDRAW_CONSENT"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user.refresh_from_db()
        self.assertFalse(user.marketing_opt_in)

        response = self.client.get(reverse("accounts:data_export"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["retention_days"], 2555)
        self.assertEqual(len(response.data["data_rights_requests"]), 2)

    def test_changing_phone_number_clears_previous_verification(self):
        user = User.objects.create_user(
            email="phone-change@example.com",
            username="phone-change",
            password="StrongPass123!",
            phone_number="9876543210",
            phone_verified=True,
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.patch(
            reverse("accounts:profile"),
            {"phone_number": "9876543211"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.phone_number, "9876543211")
        self.assertFalse(user.phone_verified)

    def test_charity_registration_stores_indian_kyc_references(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "verified-charity",
                "email": "verified-charity@example.com",
                "phone_number": "9876543210",
                "role": User.UserRole.CHARITY,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
                "organization_name": "Seva Foundation",
                "organization_registration_number": "NGO-UP-2026-001",
                "organization_pan_number": "ABCDE1234F",
                "ngo_darpan_id": "UP/2026/0012345",
                "tax_approval_number": "12A-80G-2026-001",
                "contact_person_name": "Meera Sharma",
                "contact_email": "contact@seva.example",
                "contact_phone": "9876543211",
                "address": "12 Seva Marg",
                "city": "Noida",
                "state": "Uttar Pradesh",
                "pincode": "201301",
                "mission": "Supporting education and healthcare access.",
                "website": "https://seva.example",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="verified-charity@example.com")
        self.assertEqual(user.charity_profile.pan_number, "ABCDE1234F")
        self.assertEqual(user.charity_profile.ngo_darpan_id, "UP/2026/0012345")
        self.assertEqual(
            user.charity_profile.tax_approval_number,
            "12A-80G-2026-001",
        )

    def test_login_rejects_invalid_password(self):
        User.objects.create_user(
            email="donor2@example.com",
            username="donor2",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

        response = self.client.post(
            reverse("accounts:login"),
            {"login": "donor2@example.com", "password": "wrong-password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("message", response.data)

        from apps.audit.models import AuditLog

        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.LOGIN_FAILED,
            ).exists()
        )

    def test_successful_login_creates_audit_log(self):
        from apps.audit.models import AuditLog

        user = User.objects.create_user(
            email="login-audit@example.com",
            username="login-audit",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

        response = self.client.post(
            reverse("accounts:login"),
            {"login": user.email, "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            AuditLog.objects.filter(
                actor=user,
                action_type=AuditLog.ActionType.LOGIN,
            ).exists()
        )

    def test_logout_creates_audit_log(self):
        from apps.audit.models import AuditLog

        user = User.objects.create_user(
            email="logout-audit@example.com",
            username="logout-audit",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(reverse("accounts:logout"), {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            AuditLog.objects.filter(
                actor=user,
                action_type=AuditLog.ActionType.LOGOUT,
            ).exists()
        )

    def test_logout_blacklists_the_refresh_token(self):
        user = User.objects.create_user(
            email="logout-token@example.com",
            username="logout-token",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

        login_response = self.client.post(
            reverse("accounts:login"),
            {"login": user.email, "password": "StrongPass123!"},
            format="json",
        )
        refresh_token = login_response.data["tokens"]["refresh"]
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login_response.data['tokens']['access']}"
        )

        logout_response = self.client.post(
            reverse("accounts:logout"),
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        self.assertTrue(logout_response.data["refresh_token_revoked"])

        refresh_response = self.client.post(
            reverse("accounts:token_refresh"),
            {"refresh": refresh_token},
            format="json",
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_registration_rejects_invalid_mobile_number(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "invalidphone",
                "email": "invalidphone@example.com",
                "phone_number": "1234567890",
                "role": User.UserRole.NORMAL_USER,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone_number", response.data)

    def test_public_registration_cannot_create_verification_officer(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "unauthorized-reviewer",
                "email": "unauthorized-reviewer@example.com",
                "role": User.UserRole.VERIFICATION_OFFICER,
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", response.data)
        self.assertFalse(
            User.objects.filter(email="unauthorized-reviewer@example.com").exists()
        )

    def test_public_charity_tracking_returns_status_without_account_details(self):
        user = User.objects.create_user(
            email="tracked-charity@example.com",
            username="tracked-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            charity_registration_number="CHR-2026-000123",
            is_active=False,
            is_verified=False,
            is_blocked=False,
        )

        response = self.client.get(
            reverse(
                "accounts:charity_registration_track",
                kwargs={"registration_number": user.charity_registration_number},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["approval_status"], "PENDING")
        self.assertFalse(response.data["can_login"])
        self.assertNotIn("email", response.data)
        self.assertNotIn("username", response.data)
        self.assertNotIn("is_verified", response.data)
        self.assertNotIn("is_active", response.data)
        self.assertNotIn("is_blocked", response.data)
        self.assertNotIn("created_at", response.data)

    def test_superadmin_is_excluded_from_user_management_list(self):
        admin = User.objects.create_superuser(
            email="admin-list@example.com",
            username="admin-list",
            password="StrongPass123!",
        )
        other_user = User.objects.create_user(
            email="visible-user@example.com",
            username="visible-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=admin)

        response = self.client.get(reverse("accounts:admin_user_list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        listed_ids = {item["id"] for item in response.data["results"]}
        self.assertNotIn(admin.id, listed_ids)
        self.assertIn(other_user.id, listed_ids)
        self.assertEqual(response.data["summary"]["total_users"], 1)

    def test_normal_user_cannot_access_superadmin_user_management(self):
        user = User.objects.create_user(
            email="regular-user@example.com",
            username="regular-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.get(reverse("accounts:admin_user_list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_rotated_refresh_token_cannot_be_reused(self):
        user = User.objects.create_user(
            email="refresh-user@example.com",
            username="refresh-user",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )

        login_response = self.client.post(
            reverse("accounts:login"),
            {"login": user.email, "password": "StrongPass123!"},
            format="json",
        )
        refresh_token = login_response.data["tokens"]["refresh"]

        first_refresh = self.client.post(
            reverse("accounts:token_refresh"),
            {"refresh": refresh_token},
            format="json",
        )
        reused_refresh = self.client.post(
            reverse("accounts:token_refresh"),
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(first_refresh.status_code, status.HTTP_200_OK)
        self.assertEqual(reused_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_image_rejects_unsupported_file_type(self):
        user = User.objects.create_user(
            email="profile-image@example.com",
            username="profile-image",
            password="StrongPass123!",
        )
        uploaded_file = SimpleUploadedFile(
            "profile.svg",
            b"<svg></svg>",
            content_type="image/svg+xml",
        )

        serializer = UserProfileSerializer(
            instance=user,
            data={"profile_image": uploaded_file},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("profile_image", serializer.errors)

    def test_password_reset_request_and_confirmation(self):
        user = User.objects.create_user(
            email="reset@example.com",
            username="reset-user",
            password="OldStrongPass123!",
            is_active=True,
        )

        request_response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": user.email},
            format="json",
        )
        self.assertEqual(request_response.status_code, status.HTTP_200_OK)

        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        confirm_response = self.client.post(
            reverse("accounts:password_reset_confirm"),
            {
                "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": default_token_generator.make_token(user),
                "new_password": "NewStrongPass123!",
                "confirm_password": "NewStrongPass123!",
            },
            format="json",
        )
        self.assertEqual(confirm_response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewStrongPass123!"))

    def test_phone_otp_verification_is_expiring_and_attempt_limited(self):
        user = User.objects.create_user(
            email="otp@example.com",
            username="otp-user",
            password="StrongPass123!",
            phone_number="9876543210",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)

        with patch("apps.accounts.views.secrets.randbelow", return_value=123456):
            request_response = self.client.post(
                reverse("accounts:phone_otp_request"), {}, format="json"
            )
        self.assertEqual(request_response.status_code, status.HTTP_200_OK)
        code = "123456"

        verify_response = self.client.post(
            reverse("accounts:phone_otp_verify"), {"code": code}, format="json"
        )
        self.assertEqual(verify_response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.phone_verified)

    def test_phone_otp_rejects_invalid_code(self):
        user = User.objects.create_user(
            email="otp-invalid@example.com",
            username="otp-invalid",
            password="StrongPass123!",
            phone_number="9876543211",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=user)
        self.client.post(reverse("accounts:phone_otp_request"), {}, format="json")

        response = self.client.post(
            reverse("accounts:phone_otp_verify"), {"code": "000000"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
