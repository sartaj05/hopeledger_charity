from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.notifications.models import Notification

from .models import (
    CampaignImpactAttachment,
    CharityCampaign,
    CharityOrganization,
    CampaignUpdateSubscription,
    SavedCharity,
)


class CharityPrivacyApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="charity-reviewer@example.com",
            username="charity-reviewer",
            password="StrongPass123!",
        )
        self.charity_user = User.objects.create_user(
            email="public-charity@example.com",
            username="public-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.donor = User.objects.create_user(
            email="charity-donor@example.com",
            username="charity-donor",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Seva Foundation",
            registration_number="NGO-PRIVACY-001",
            pan_number="ABCDE1234F",
            ngo_darpan_id="DARPAN-PRIVATE-001",
            tax_approval_number="80G-PRIVATE-001",
            contact_person_name="Private Contact",
            contact_email="private-contact@example.com",
            contact_phone="9876543210",
            address="Private office address",
            city="Noida",
            state="Uttar Pradesh",
            pincode="201301",
            mission="Public mission",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
            certificate_document=SimpleUploadedFile(
                "certificate.pdf", b"private certificate", content_type="application/pdf"
            ),
        )
        self.campaign = CharityCampaign.objects.create(
            charity=self.charity,
            title="Education kits",
            description="Provide learning kits to rural students.",
            goal_amount="10000.00",
            collected_amount="4000.00",
            status=CharityCampaign.CampaignStatus.ACTIVE,
            is_public=True,
        )

    def test_public_charity_detail_does_not_expose_private_kyc(self):
        response = self.client.get(
            reverse("charities:charity_detail", kwargs={"pk": self.charity.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("pan_number", response.data)
        self.assertNotIn("ngo_darpan_id", response.data)
        self.assertNotIn("tax_approval_number", response.data)
        self.assertNotIn("contact_email", response.data)
        self.assertNotIn("certificate_document", response.data)
        self.assertNotIn("certificate_download_url", response.data)

    def test_certificate_download_requires_owner_or_reviewer(self):
        response = self.client.get(
            reverse(
                "charities:charity_certificate_download",
                kwargs={"pk": self.charity.id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.admin)
        response = self.client.get(
            reverse(
                "charities:charity_certificate_download",
                kwargs={"pk": self.charity.id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(response.streaming_content), b"private certificate")

    def test_reviewer_can_activate_payment_onboarding_for_approved_charity(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse(
                "charities:admin_charity_payment_onboarding",
                kwargs={"pk": self.charity.id},
            ),
            {
                "payment_onboarding_status": "ACTIVE",
                "payment_merchant_account_id": "acc_RazorpaySeva001",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.charity.refresh_from_db()
        self.assertEqual(self.charity.payment_onboarding_status, "ACTIVE")
        self.assertEqual(
            self.charity.payment_merchant_account_id,
            "acc_RazorpaySeva001",
        )

    def test_payment_onboarding_cannot_activate_unapproved_charity(self):
        self.charity.verification_status = CharityOrganization.VerificationStatus.PENDING
        self.charity.is_verified = False
        self.charity.save(update_fields=["verification_status", "is_verified", "updated_at"])
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse(
                "charities:admin_charity_payment_onboarding",
                kwargs={"pk": self.charity.id},
            ),
            {
                "payment_onboarding_status": "ACTIVE",
                "payment_merchant_account_id": "acc_RazorpaySeva001",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("approved", str(response.data).lower())

    def test_fcra_controls_require_evidence_before_foreign_donations(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("charities:admin_charity_fcra", kwargs={"pk": self.charity.id}),
            {
                "fcra_status": "REGISTERED",
                "accepts_foreign_donations": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("registration number", str(response.data).lower())

        response = self.client.post(
            reverse("charities:admin_charity_fcra", kwargs={"pk": self.charity.id}),
            {
                "fcra_status": "REGISTERED",
                "fcra_registration_number": "FCRA-REG-001",
                "accepts_foreign_donations": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.charity.refresh_from_db()
        self.assertTrue(self.charity.can_receive_foreign_donations)

    def test_fcra_controls_cannot_activate_unverified_charity(self):
        self.charity.is_verified = False
        self.charity.save(update_fields=["is_verified", "updated_at"])
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("charities:admin_charity_fcra", kwargs={"pk": self.charity.id}),
            {
                "fcra_status": "PRIOR_PERMISSION",
                "fcra_prior_permission_reference": "PP-001",
                "accepts_foreign_donations": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("approved", str(response.data).lower())

    def test_verification_documents_can_be_uploaded_reviewed_and_downloaded(self):
        self.client.force_authenticate(user=self.charity_user)
        upload_response = self.client.post(
            reverse("charities:verification_document_list_create"),
            {
                "document_type": "PAN_CARD",
                "title": "Organization PAN",
                "file": SimpleUploadedFile(
                    "pan.pdf",
                    b"%PDF-1.7\npan proof",
                    content_type="application/pdf",
                ),
            },
            format="multipart",
        )
        self.assertEqual(upload_response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("file", upload_response.data)
        self.assertIn("download_url", upload_response.data)
        document_id = upload_response.data["id"]

        self.client.force_authenticate(user=self.admin)
        review_response = self.client.post(
            reverse("charities:verification_document_review", kwargs={"pk": document_id}),
            {"review_status": "VERIFIED"},
            format="json",
        )
        self.assertEqual(review_response.status_code, status.HTTP_200_OK)
        self.assertEqual(review_response.data["review_status"], "VERIFIED")

        download_response = self.client.get(
            reverse("charities:verification_document_download", kwargs={"pk": document_id})
        )
        self.assertEqual(download_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            b"".join(download_response.streaming_content), b"%PDF-1.7\npan proof"
        )

    def test_verification_document_rejects_spoofed_pdf_upload(self):
        self.client.force_authenticate(user=self.charity_user)
        response = self.client.post(
            reverse("charities:verification_document_list_create"),
            {
                "document_type": "PAN_CARD",
                "title": "Spoofed document",
                "file": SimpleUploadedFile(
                    "spoofed.pdf",
                    b"not a pdf",
                    content_type="application/pdf",
                ),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("file", response.data)

    def test_donor_can_save_favorite_and_remove_an_approved_charity(self):
        self.client.force_authenticate(user=self.donor)

        save_response = self.client.post(
            reverse("charities:saved_charity_list"),
            {"charity_id": self.charity.id, "is_favorite": True},
            format="json",
        )

        self.assertEqual(save_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(save_response.data["is_favorite"])
        self.assertEqual(
            save_response.data["charity"]["organization_name"],
            self.charity.organization_name,
        )
        self.assertTrue(
            SavedCharity.objects.filter(user=self.donor, charity=self.charity).exists()
        )

        listed = self.client.get(reverse("charities:saved_charity_list"))
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data["results"]), 1)

        detail_url = reverse(
            "charities:saved_charity_detail",
            kwargs={"charity_id": self.charity.id},
        )
        favorite_response = self.client.patch(
            detail_url,
            {"is_favorite": False},
            format="json",
        )
        self.assertEqual(favorite_response.status_code, status.HTTP_200_OK)
        self.assertFalse(favorite_response.data["is_favorite"])

        public_detail = self.client.get(
            reverse("charities:charity_detail", kwargs={"pk": self.charity.id})
        )
        self.assertTrue(public_detail.data["is_saved"])
        self.assertFalse(public_detail.data["is_favorite"])

        delete_response = self.client.delete(detail_url)
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            SavedCharity.objects.filter(user=self.donor, charity=self.charity).exists()
        )

    def test_saving_requires_a_normal_user_and_public_charity(self):
        response = self.client.post(
            reverse("charities:saved_charity_list"),
            {"charity_id": self.charity.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.charity_user)
        response = self.client.post(
            reverse("charities:saved_charity_list"),
            {"charity_id": self.charity.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_charity_can_publish_impact_update_and_private_expense_proof(self):
        self.client.force_authenticate(user=self.charity_user)
        update_response = self.client.post(
            reverse(
                "charities:campaign_impact_updates",
                kwargs={"campaign_id": self.campaign.id},
            ),
            {
                "title": "First delivery completed",
                "description": "Learning kits reached the first school.",
                "milestone_label": "First school served",
                "milestone_percent": 40,
                "amount_spent": "2500.00",
                "is_published": True,
            },
            format="json",
        )
        self.assertEqual(update_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(update_response.data["milestone_percent"], 40)
        update_id = update_response.data["id"]

        proof_response = self.client.post(
            reverse(
                "charities:campaign_impact_attachment_create",
                kwargs={"update_id": update_id},
            ),
            {
                "attachment_type": "EXPENSE_PROOF",
                "caption": "Vendor invoice",
                "file": SimpleUploadedFile(
                    "invoice.pdf",
                    b"%PDF-1.7\nexpense proof",
                    content_type="application/pdf",
                ),
            },
            format="multipart",
        )
        self.assertEqual(proof_response.status_code, status.HTTP_201_CREATED)
        attachment = CampaignImpactAttachment.objects.get(impact_update_id=update_id)
        self.assertFalse(attachment.is_public)

        self.client.force_authenticate(user=None)
        public_response = self.client.get(reverse("charities:public_campaign_list"))
        self.assertEqual(public_response.status_code, status.HTTP_200_OK)
        public_campaign = next(
            item
            for item in public_response.data["results"]
            if item["id"] == self.campaign.id
        )
        self.assertEqual(len(public_campaign["impact_updates"]), 1)
        self.assertEqual(public_campaign["impact_updates"][0]["attachments"], [])

        attachment.is_public = True
        attachment.save(update_fields=["is_public", "updated_at"])
        public_response = self.client.get(reverse("charities:public_campaign_list"))
        public_campaign = next(
            item
            for item in public_response.data["results"]
            if item["id"] == self.campaign.id
        )
        self.assertEqual(
            public_campaign["impact_updates"][0]["attachments"][0]["attachment_type"],
            "EXPENSE_PROOF",
        )
        download_response = self.client.get(
            reverse(
                "charities:campaign_impact_attachment_download",
                kwargs={"pk": attachment.id},
            )
        )
        self.assertEqual(download_response.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(download_response.streaming_content), b"%PDF-1.7\nexpense proof")

    def test_impact_update_rejects_invalid_milestone_progress(self):
        self.client.force_authenticate(user=self.charity_user)
        response = self.client.post(
            reverse(
                "charities:campaign_impact_updates",
                kwargs={"campaign_id": self.campaign.id},
            ),
            {
                "title": "Invalid update",
                "description": "This should not be accepted.",
                "milestone_percent": 101,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("milestone_percent", response.data)

    def test_donor_can_subscribe_to_campaign_updates_and_receive_notification(self):
        self.client.force_authenticate(user=self.donor)
        subscription_url = reverse(
            "charities:campaign_subscription_detail",
            kwargs={"campaign_id": self.campaign.id},
        )
        subscribe_response = self.client.post(
            subscription_url,
            {"notify_push": False},
            format="json",
        )
        self.assertEqual(subscribe_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(subscribe_response.data["subscribed"])
        self.assertFalse(subscribe_response.data["notify_push"])
        self.assertTrue(
            CampaignUpdateSubscription.objects.filter(
                user=self.donor,
                campaign=self.campaign,
            ).exists()
        )

        public_response = self.client.get(
            reverse("charities:public_campaign_list")
        )
        campaign_data = next(
            item
            for item in public_response.data["results"]
            if item["id"] == self.campaign.id
        )
        self.assertTrue(campaign_data["is_subscribed"])

        self.client.force_authenticate(user=self.charity_user)
        update_response = self.client.post(
            reverse(
                "charities:campaign_impact_updates",
                kwargs={"campaign_id": self.campaign.id},
            ),
            {
                "title": "Second delivery completed",
                "description": "The next group of kits reached families.",
            },
            format="json",
        )
        self.assertEqual(update_response.status_code, status.HTTP_201_CREATED)
        notification = Notification.objects.get(
            recipient=self.donor,
            notification_type=Notification.NotificationType.CAMPAIGN_IMPACT_UPDATE,
        )
        self.assertEqual(notification.metadata["campaign_id"], self.campaign.id)
        self.assertFalse(notification.push_deliveries.exists())

        self.client.force_authenticate(user=self.donor)
        patch_response = self.client.patch(
            subscription_url,
            {"notify_push": True},
            format="json",
        )
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)
        self.assertTrue(patch_response.data["notify_push"])

        list_response = self.client.get(
            reverse("charities:campaign_subscription_list")
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data["results"]), 1)

        delete_response = self.client.delete(subscription_url)
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            CampaignUpdateSubscription.objects.filter(
                user=self.donor,
                campaign=self.campaign,
            ).exists()
        )

    def test_public_campaign_share_preview_contains_social_metadata(self):
        response = self.client.get(
            reverse(
                "charities:campaign_share_preview",
                kwargs={"pk": self.campaign.id},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = response.content.decode()
        self.assertIn('property="og:title"', content)
        self.assertIn("Education kits", content)
        self.assertIn('name="twitter:card"', content)
        self.assertIn("/campaigns/", content)

        campaigns = self.client.get(reverse("charities:public_campaign_list"))
        campaign_data = next(
            item
            for item in campaigns.data["results"]
            if item["id"] == self.campaign.id
        )
        self.assertTrue(campaign_data["share_url"].endswith(f"/campaigns/{self.campaign.id}"))
