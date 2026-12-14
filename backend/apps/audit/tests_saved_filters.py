from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import AdminSavedFilter


class AdminSavedFilterApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="saved-filter-admin@example.com",
            username="saved-filter-admin",
            password="StrongPass123!",
        )
        self.other = User.objects.create_superuser(
            email="saved-filter-other@example.com",
            username="saved-filter-other",
            password="StrongPass123!",
        )
        self.client.force_authenticate(user=self.admin)

    def test_admin_can_create_filter_list_update_and_delete_own_preset(self):
        response = self.client.post(
            reverse("audit:admin_saved_filter_list"),
            {
                "name": "High-severity fraud",
                "scope": AdminSavedFilter.Scope.FRAUD_ALERTS,
                "filters": {"severity": "HIGH", "status": "OPEN"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        saved_filter_id = response.data["id"]
        listing = self.client.get(
            reverse("audit:admin_saved_filter_list"),
            {"scope": AdminSavedFilter.Scope.FRAUD_ALERTS},
        )
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["results"][0]["name"], "High-severity fraud")

        update = self.client.patch(
            reverse("audit:admin_saved_filter_detail", kwargs={"pk": saved_filter_id}),
            {"filters": {"severity": "CRITICAL"}},
            format="json",
        )
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data["filters"]["severity"], "CRITICAL")

        delete = self.client.delete(
            reverse("audit:admin_saved_filter_detail", kwargs={"pk": saved_filter_id})
        )
        self.assertEqual(delete.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_cannot_read_another_admins_preset(self):
        saved_filter = AdminSavedFilter.objects.create(
            owner=self.other,
            name="Other preset",
            scope=AdminSavedFilter.Scope.DONATIONS,
            filters={"status": "SUCCESS"},
        )

        response = self.client.get(
            reverse("audit:admin_saved_filter_detail", kwargs={"pk": saved_filter.id})
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
