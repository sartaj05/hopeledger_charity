from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import AdminStepUpToken, User, WebAuthnChallenge, WebAuthnCredential


@override_settings(
    WEBAUTHN_ENABLED=True,
    WEBAUTHN_RP_ID="localhost",
    WEBAUTHN_ORIGIN="http://localhost:5173",
    WEBAUTHN_USER_VERIFICATION_REQUIRED=True,
    ADMIN_STEP_UP_REQUIRED=True,
)
class AdminHardwareKeyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="hardware-admin@example.com",
            username="hardware-admin",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_active=True,
            is_verified=True,
        )
        self.target = User.objects.create_user(
            email="hardware-target@example.com",
            username="hardware-target",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.admin)

    def test_registration_options_require_cross_platform_authenticator(self):
        response = self.client.post(
            "/api/accounts/admin/hardware-keys/registration/options/",
            {"device_name": "YubiKey 5"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["publicKey"]["authenticatorSelection"]["authenticatorAttachment"],
            "cross-platform",
        )
        self.assertEqual(
            WebAuthnChallenge.objects.get(
                id=response.data["challenge_id"],
            ).purpose,
            WebAuthnChallenge.Purpose.ADMIN_REGISTRATION,
        )

    @patch("apps.accounts.views.verify_registration")
    def test_registration_marks_credential_as_hardware_key(self, verify_registration):
        credential = WebAuthnCredential.objects.create(
            user=self.admin,
            credential_id="YWRtaW4ta2V5",
            public_key="cHVibGljLWtleQ",
            is_hardware_key=True,
            device_name="YubiKey 5",
        )
        verify_registration.return_value = credential
        options = self.client.post(
            "/api/accounts/admin/hardware-keys/registration/options/",
            {"device_name": "YubiKey 5"},
            format="json",
        )

        response = self.client.post(
            "/api/accounts/admin/hardware-keys/registration/verify/",
            {
                "ceremony_token": options.data["challenge_token"],
                "credential": {"id": "admin-key"},
                "device_name": "YubiKey 5",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        verify_registration.assert_called_once()
        self.assertTrue(verify_registration.call_args.kwargs["hardware_key"])
        self.assertEqual(
            verify_registration.call_args.kwargs["purpose"],
            WebAuthnChallenge.Purpose.ADMIN_REGISTRATION,
        )

    @patch("apps.accounts.views.verify_authentication")
    def test_hardware_key_step_up_issues_method_bound_admin_token(self, verify_authentication):
        credential = WebAuthnCredential.objects.create(
            user=self.admin,
            credential_id="YWRtaW4ta2V5",
            public_key="cHVibGljLWtleQ",
            is_hardware_key=True,
            device_name="YubiKey 5",
        )
        options = self.client.post(
            "/api/accounts/admin/hardware-keys/step-up/options/",
            {},
            format="json",
        )
        self.assertEqual(options.status_code, 200)
        self.assertEqual(len(options.data["publicKey"]["allowCredentials"]), 1)
        verify_authentication.return_value = (self.admin, credential)

        response = self.client.post(
            "/api/accounts/admin/hardware-keys/step-up/verify/",
            {
                "ceremony_token": options.data["challenge_token"],
                "credential": {"id": "admin-key"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        step_up = AdminStepUpToken.objects.get(user=self.admin)
        self.assertEqual(step_up.method, AdminStepUpToken.Method.HARDWARE_KEY)
        self.assertTrue(response.data["step_up_token"])

    def test_admin_without_hardware_key_cannot_request_step_up(self):
        response = self.client.post(
            "/api/accounts/admin/hardware-keys/step-up/options/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
