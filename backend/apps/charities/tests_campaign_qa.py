from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import CampaignQuestion, CharityCampaign, CharityOrganization


class CampaignFAQAndQATests(APITestCase):
    def setUp(self):
        self.charity_user = User.objects.create_user(
            email="qa-charity@example.com",
            username="qa-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.donor = User.objects.create_user(
            email="qa-donor@example.com",
            username="qa-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.other_donor = User.objects.create_user(
            email="qa-other-donor@example.com",
            username="qa-other-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="QA Support Foundation",
            registration_number="QA-FOUNDATION-001",
            contact_person_name="QA Contact",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="QA Road",
            city="Bhopal",
            state="Madhya Pradesh",
            pincode="462001",
            mission="Answer donor questions.",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="Community health camp",
            description="Fund a local health camp.",
            goal_amount="100000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def test_charity_faq_is_public_and_donor_question_can_be_moderated(self):
        self.client.force_authenticate(user=self.charity_user)
        faq_response = self.client.post(
            reverse(
                "charities:campaign_faqs",
                kwargs={"campaign_id": self.campaign.id},
            ),
            {
                "question": "How will the donation be used?",
                "answer": "It will fund medicines and volunteer support.",
                "display_order": 1,
            },
            format="json",
        )
        self.assertEqual(faq_response.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.donor)
        public_before = self.client.get(
            reverse("charities:public_campaign_qa", kwargs={"pk": self.campaign.id})
        )
        self.assertEqual(public_before.status_code, status.HTTP_200_OK)
        self.assertEqual(len(public_before.data["faqs"]), 1)
        self.assertEqual(public_before.data["questions"], [])

        question_response = self.client.post(
            reverse(
                "charities:campaign_question_create",
                kwargs={"pk": self.campaign.id},
            ),
            {"question": "When is the health camp scheduled to begin?"},
            format="json",
        )
        self.assertEqual(question_response.status_code, status.HTTP_201_CREATED)
        question_id = question_response.data["id"]
        self.assertEqual(question_response.data["status"], CampaignQuestion.Status.PENDING)

        self.client.force_authenticate(user=self.charity_user)
        queue_response = self.client.get(
            reverse("charities:admin_campaign_question_list")
        )
        self.assertEqual(queue_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(queue_response.data["results"]), 1)

        moderation_response = self.client.patch(
            reverse(
                "charities:admin_campaign_question_moderate",
                kwargs={"pk": question_id},
            ),
            {
                "status": CampaignQuestion.Status.APPROVED,
                "answer": "The camp begins on the first Monday of next month.",
            },
            format="json",
        )
        self.assertEqual(moderation_response.status_code, status.HTTP_200_OK)
        self.assertEqual(moderation_response.data["status"], CampaignQuestion.Status.APPROVED)

        public_after = self.client.get(
            reverse("charities:public_campaign_qa", kwargs={"pk": self.campaign.id})
        )
        self.assertEqual(len(public_after.data["questions"]), 1)
        self.assertIn("first Monday", public_after.data["questions"][0]["answer"])
        self.assertEqual(public_after.data["questions"][0]["asked_by_display"], "Donor")

    def test_normal_donor_cannot_moderate_questions(self):
        question = CampaignQuestion.objects.create(
            campaign=self.campaign,
            asked_by=self.donor,
            question="Can you share the camp location details?",
        )
        self.client.force_authenticate(user=self.other_donor)

        response = self.client.patch(
            reverse(
                "charities:admin_campaign_question_moderate",
                kwargs={"pk": question.id},
            ),
            {
                "status": CampaignQuestion.Status.APPROVED,
                "answer": "The location will be announced soon.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_rejected_question_requires_moderation_note(self):
        question = CampaignQuestion.objects.create(
            campaign=self.campaign,
            asked_by=self.donor,
            question="Can you share the camp location details?",
        )
        self.client.force_authenticate(user=self.charity_user)

        response = self.client.patch(
            reverse(
                "charities:admin_campaign_question_moderate",
                kwargs={"pk": question.id},
            ),
            {"status": CampaignQuestion.Status.REJECTED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
