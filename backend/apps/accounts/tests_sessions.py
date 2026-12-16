from django.test import TestCase
from django.core.cache import cache
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.test import APIClient

from .models import User, UserSession


class UserSessionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        self.user = User.objects.create_user(
            email="sessions-donor@example.com",
            username="sessions-donor",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )

    def tearDown(self):
        cache.clear()
        super().tearDown()

    def login(self, user_agent, ip_address):
        response = self.client.post(
            "/api/accounts/login/",
            {"login": self.user.email, "password": "StrongPass123!"},
            format="json",
            HTTP_USER_AGENT=user_agent,
            REMOTE_ADDR=ip_address,
        )
        self.assertEqual(response.status_code, 200)
        return response.data["tokens"]

    def authenticate(self, access_token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")

    def test_login_persists_session_and_exposes_stable_session_claim(self):
        tokens = self.login("HopeLedger Web", "192.0.2.10")

        refresh = RefreshToken(tokens["refresh"])
        session = UserSession.objects.get(user=self.user)
        self.assertEqual(session.session_id, refresh["session_id"])
        self.assertEqual(session.user_agent, "HopeLedger Web")
        self.assertEqual(session.ip_address, "192.0.2.10")
        self.assertEqual(str(refresh["session_id"]), str(refresh["jti"]))

        self.authenticate(tokens["access"])
        response = self.client.get("/api/accounts/sessions/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["current_session_id"], session.session_id)
        self.assertTrue(response.data["sessions"][0]["is_current"])

    def test_revoke_all_preserves_current_session_by_default(self):
        first_tokens = self.login("Browser one", "192.0.2.11")
        second_tokens = self.login("Browser two", "192.0.2.12")
        first_session = UserSession.objects.get(
            session_id=RefreshToken(first_tokens["refresh"])["session_id"]
        )
        second_session = UserSession.objects.get(
            session_id=RefreshToken(second_tokens["refresh"])["session_id"]
        )

        self.authenticate(first_tokens["access"])
        response = self.client.post(
            "/api/accounts/sessions/revoke-all/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["revoked_count"], 1)
        first_session.refresh_from_db()
        second_session.refresh_from_db()
        self.assertIsNone(first_session.revoked_at)
        self.assertIsNotNone(second_session.revoked_at)

    def test_user_can_revoke_a_specific_session(self):
        tokens = self.login("Tablet", "192.0.2.13")
        session = UserSession.objects.get(
            session_id=RefreshToken(tokens["refresh"])["session_id"]
        )
        self.authenticate(tokens["access"])

        response = self.client.delete(f"/api/accounts/sessions/{session.session_id}/")

        self.assertEqual(response.status_code, 200)
        session.refresh_from_db()
        self.assertIsNotNone(session.revoked_at)
