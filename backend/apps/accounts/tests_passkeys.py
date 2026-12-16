from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import User, WebAuthnChallenge, WebAuthnCredential


@override_settings(
    WEBAUTHN_ENABLED=True,
    WEBAUTHN_RP_ID="localhost",
    WEBAUTHN_ORIGIN="http://localhost:5173",
    WEBAUTHN_USER_VERIFICATION_REQUIRED=True,
)
class WebAuthnPasskeyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="passkey-donor@example.com",
            username="passkey-donor",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )

    def test_authenticated_user_can_request_registration_options(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/api/accounts/passkeys/registration/options/",
            {"device_name": "Donor laptop"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("publicKey", response.data)
        self.assertEqual(response.data["publicKey"]["rp"]["id"], "localhost")
        self.assertEqual(response.data["device_name"], "Donor laptop")
        self.assertEqual(
            WebAuthnChallenge.objects.filter(
                user=self.user,
                purpose=WebAuthnChallenge.Purpose.REGISTRATION,
            ).count(),
            1,
        )

    @patch("apps.accounts.webauthn.parse_registration_credential_json")
    @patch("apps.accounts.webauthn.verify_registration_response")
    def test_registration_verification_persists_credential_and_is_single_use(
        self,
        verify_response,
        parse_credential,
    ):
        self.client.force_authenticate(user=self.user)
        options = self.client.post(
            "/api/accounts/passkeys/registration/options/",
            {"device_name": "Phone"},
            format="json",
        )
        verify_response.return_value = SimpleNamespace(
            credential_id=b"credential-id",
            credential_public_key=b"public-key",
            sign_count=0,
        )
        parse_credential.return_value = object()
        payload = {
            "ceremony_token": options.data["challenge_token"],
            "credential": {"id": "credential-id"},
            "device_name": "Phone",
        }

        response = self.client.post(
            "/api/accounts/passkeys/registration/verify/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        credential = WebAuthnCredential.objects.get(user=self.user)
        self.assertEqual(credential.device_name, "Phone")
        self.assertIsNotNone(
            WebAuthnChallenge.objects.get(
                id=options.data["challenge_id"],
            ).used_at
        )

        replay = self.client.post(
            "/api/accounts/passkeys/registration/verify/",
            payload,
            format="json",
        )
        self.assertEqual(replay.status_code, 400)
        self.assertEqual(WebAuthnCredential.objects.filter(user=self.user).count(), 1)

    def test_authentication_options_require_an_active_enrolled_passkey(self):
        response = self.client.post(
            "/api/accounts/passkeys/authentication/options/",
            {"login": self.user.email},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        WebAuthnCredential.objects.create(
            user=self.user,
            credential_id="Y3JlZGVudGlhbC1pZA",
            public_key="cHVibGljLWtleQ",
        )
        response = self.client.post(
            "/api/accounts/passkeys/authentication/options/",
            {"login": self.user.email},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["publicKey"]["rpId"], "localhost")
        self.assertEqual(len(response.data["publicKey"]["allowCredentials"]), 1)

    @patch("apps.accounts.webauthn.parse_authentication_credential_json")
    @patch("apps.accounts.webauthn.verify_authentication_response")
    def test_passkey_authentication_issues_tokens_and_updates_counter(
        self,
        verify_response,
        parse_credential,
    ):
        WebAuthnCredential.objects.create(
            user=self.user,
            credential_id="Y3JlZGVudGlhbC1pZA",
            public_key="cHVibGljLWtleQ",
            sign_count=0,
        )
        options = self.client.post(
            "/api/accounts/passkeys/authentication/options/",
            {"login": self.user.email},
            format="json",
        )
        parse_credential.return_value = SimpleNamespace(raw_id=b"credential-id")
        verify_response.return_value = SimpleNamespace(new_sign_count=1)

        response = self.client.post(
            "/api/accounts/passkeys/authentication/verify/",
            {
                "ceremony_token": options.data["challenge_token"],
                "credential": {"id": "credential-id"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data["tokens"])
        credential = WebAuthnCredential.objects.get(user=self.user)
        self.assertEqual(credential.sign_count, 1)
        self.assertIsNotNone(credential.last_used_at)

    def test_user_can_revoke_only_their_own_passkey(self):
        credential = WebAuthnCredential.objects.create(
            user=self.user,
            credential_id="Y3JlZGVudGlhbC1pZA",
            public_key="cHVibGljLWtleQ",
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(
            f"/api/accounts/passkeys/{credential.credential_id}/",
        )

        self.assertEqual(response.status_code, 200)
        credential.refresh_from_db()
        self.assertIsNotNone(credential.revoked_at)
