from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.help_requests.models import HelpRequest

from .models import CharityCampaign, CharityOrganization


class PublicDiscoveryApiTests(APITestCase):
    def setUp(self):
        self.charity_user = User.objects.create_user(
            email="discovery-charity@example.com",
            username="discovery-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.other_charity_user = User.objects.create_user(
            email="discovery-other@example.com",
            username="discovery-other",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Learning Bridge",
            registration_number="DISCOVERY-001",
            contact_person_name="Asha",
            contact_email="asha@learning-bridge.example",
            contact_phone="9876543210",
            address="Main road",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Education and learning access",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.other_charity = CharityOrganization.objects.create(
            user=self.other_charity_user,
            organization_name="Health First",
            registration_number="DISCOVERY-002",
            contact_person_name="Ravi",
            contact_email="ravi@health-first.example",
            contact_phone="9876543211",
            address="Hospital road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Community healthcare",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="School kits for children",
            description="Books and uniforms for students.",
            goal_amount="10000.00",
            collected_amount="4000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )
        self.other_campaign = CharityCampaign.objects.create(
            charity=self.other_charity,
            title="Community clinic supplies",
            description="Medical supplies for a clinic.",
            goal_amount="20000.00",
            collected_amount="2000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def test_public_campaign_search_state_pagination_and_detail(self):
        response = self.client.get(
            reverse("charities:public_campaign_list"),
            {"q": "school", "state": "Uttar Pradesh", "page_size": 1},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.campaign.id)
        self.assertIsNone(response.data["next"])

        detail = self.client.get(
            reverse("charities:public_campaign_detail", kwargs={"pk": self.campaign.id})
        )
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["title"], "School kits for children")

    def test_public_charity_search_and_state_filter_are_server_side(self):
        response = self.client.get(
            reverse("charities:charity_list"),
            {"search": "health", "state": "Maharashtra"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.other_charity.id)


class PublicHelpRequestDiscoveryApiTests(APITestCase):
    def test_public_help_request_supports_search_state_urgency_and_ordering(self):
        requester = User.objects.create_user(
            email="discovery-beneficiary@example.com",
            username="discovery-beneficiary",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        HelpRequest.objects.create(
            requester=requester,
            full_name="Meena Devi",
            phone_number="9876543210",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            category=HelpRequest.RequestCategory.MEDICAL,
            title="Urgent medical support",
            reason="Treatment support is required.",
            required_amount="12000.00",
            verification_status=HelpRequest.VerificationStatus.VERIFIED,
            is_public=True,
            is_urgent=True,
        )
        HelpRequest.objects.create(
            requester=requester,
            full_name="Ravi Kumar",
            phone_number="9876543211",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            category=HelpRequest.RequestCategory.EDUCATION,
            title="School fee support",
            reason="Education support is required.",
            required_amount="8000.00",
            verification_status=HelpRequest.VerificationStatus.VERIFIED,
            is_public=True,
            is_urgent=False,
        )

        response = self.client.get(
            reverse("help_requests:public_help_requests"),
            {
                "search": "medical",
                "state": "Uttar Pradesh",
                "urgent": "true",
                "ordering": "urgent",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Urgent medical support")
