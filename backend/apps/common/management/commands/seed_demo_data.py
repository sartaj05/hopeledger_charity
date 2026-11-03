from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.charities.models import CharityCampaign, CharityOrganization
from apps.donations.models import Donation, DonationTransaction, PublicLedgerEntry
from apps.fraud.models import FraudAlert
from apps.help_requests.models import HelpRequest
from apps.notifications.models import Notification


DEMO_PASSWORDS = {
    "superadmin@charitytrust.local": "Admin@12345",
    "user@charitytrust.local": "User@12345",
    "charity@charitytrust.local": "Charity@12345",
}


class Command(BaseCommand):
    help = "Create or update realistic local demo data for HopeLedger."

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()
        admin = self.upsert_user(
            email="superadmin@charitytrust.local",
            username="superadmin",
            role=User.UserRole.SUPERADMIN,
            first_name="Aarav",
            last_name="Mehta",
            phone_number="9876500001",
            is_staff=True,
            is_superuser=True,
            is_active=True,
            is_verified=True,
        )
        donor = self.upsert_user(
            email="user@charitytrust.local",
            username="demo_donor",
            role=User.UserRole.NORMAL_USER,
            first_name="Riya",
            last_name="Sharma",
            phone_number="9876500002",
            is_active=True,
            is_verified=True,
            address="Sector 62, Noida, Uttar Pradesh",
        )
        charity_user = self.upsert_user(
            email="charity@charitytrust.local",
            username="helping_hands",
            role=User.UserRole.CHARITY,
            first_name="Kabir",
            last_name="Verma",
            phone_number="9876500003",
            is_active=True,
            is_verified=True,
            charity_registration_number="CHR-2026-000001",
        )

        charity, _ = CharityOrganization.objects.update_or_create(
            user=charity_user,
            defaults={
                "organization_name": "Helping Hands Foundation",
                "registration_number": "NGO/REG/2026/001",
                "contact_person_name": "Kabir Verma",
                "contact_email": charity_user.email,
                "contact_phone": charity_user.phone_number,
                "address": "12 Community Road, Noida",
                "city": "Noida",
                "state": "Uttar Pradesh",
                "pincode": "201301",
                "mission": "Supporting children’s education and emergency family care.",
                "website": "https://example.org/helping-hands",
                "verification_status": CharityOrganization.VerificationStatus.APPROVED,
                "is_verified": True,
                "is_blocked": False,
                "approved_by": admin,
                "approved_at": now,
                "total_received_amount": Decimal("35000.00"),
            },
        )

        campaign, _ = CharityCampaign.objects.update_or_create(
            charity=charity,
            title="Bright Futures: School Kits for 100 Children",
            defaults={
                "description": "Provide school bags, books, uniforms, and learning supplies to children from low-income families.",
                "goal_amount": Decimal("75000.00"),
                "collected_amount": Decimal("25000.00"),
                "start_date": now.date() - timedelta(days=20),
                "end_date": now.date() + timedelta(days=70),
                "status": CharityCampaign.CampaignStatus.ACTIVE,
                "is_public": True,
            },
        )
        CharityCampaign.objects.update_or_create(
            charity=charity,
            title="Community Health Camp 2026",
            defaults={
                "description": "A pending campaign for free check-ups and essential medicines in underserved neighborhoods.",
                "goal_amount": Decimal("50000.00"),
                "collected_amount": Decimal("0.00"),
                "start_date": now.date() + timedelta(days=15),
                "end_date": now.date() + timedelta(days=100),
                "status": CharityCampaign.CampaignStatus.PENDING,
                "is_public": False,
            },
        )

        help_request, _ = HelpRequest.objects.update_or_create(
            requester=donor,
            title="Medical support for Meera’s treatment",
            defaults={
                "full_name": "Meera Sharma",
                "phone_number": "9876500012",
                "city": "Noida",
                "state": "Uttar Pradesh",
                "pincode": "201304",
                "category": HelpRequest.RequestCategory.MEDICAL,
                "reason": "Support is needed for surgery and follow-up medicines after an unexpected medical emergency.",
                "required_amount": Decimal("50000.00"),
                "received_amount": Decimal("12500.00"),
                "verification_status": HelpRequest.VerificationStatus.VERIFIED,
                "is_public": True,
                "is_urgent": True,
                "is_blocked": False,
                "verified_by": admin,
                "verified_at": now,
            },
        )

        charity_donation = self.upsert_successful_donation(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("15000.00"),
            charity=charity,
            message="Keep up the good work in the community.",
        )
        campaign_donation = self.upsert_successful_donation(
            donor=donor,
            donation_type=Donation.DonationType.CAMPAIGN,
            amount=Decimal("10000.00"),
            charity=charity,
            campaign=campaign,
            message="Every child deserves the tools to learn.",
        )
        help_donation = self.upsert_successful_donation(
            donor=admin,
            donation_type=Donation.DonationType.HELP_REQUEST,
            amount=Decimal("12500.00"),
            help_request=help_request,
            message="Wishing Meera a smooth recovery.",
        )

        self.create_notification(
            donor,
            "Donation successful",
            "Your demo donation was recorded in the public ledger.",
            Notification.NotificationType.DONATION_SUCCESSFUL,
            charity_donation,
            "/user/donations",
        )
        self.create_notification(
            charity_user,
            "New donation received",
            "Helping Hands Foundation received a demo donation of ₹15,000.",
            Notification.NotificationType.DONATION_RECEIVED,
            charity_donation,
            "/charity/donations",
        )
        self.create_notification(
            admin,
            "Demo data loaded",
            "Demo dashboards now contain users, requests, campaigns, donations, and audit activity.",
            Notification.NotificationType.SYSTEM_ALERT,
            None,
            "/superadmin/dashboard",
        )

        AuditLog.objects.get_or_create(
            actor=admin,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_APPROVED,
            target_model="charityorganization",
            target_id=str(charity.id),
            message="Demo charity profile approved during seed setup.",
            defaults={
                "severity": AuditLog.Severity.MEDIUM,
                "target_display": charity.organization_name,
                "metadata": {"demo": True},
            },
        )
        FraudAlert.objects.get_or_create(
            alert_type=FraudAlert.AlertType.LARGE_DONATION,
            title="Demo review: unusually large donation",
            defaults={
                "severity": FraudAlert.Severity.MEDIUM,
                "status": FraudAlert.Status.OPEN,
                "user": donor,
                "donation": campaign_donation,
                "description": "Demo alert for testing the SuperAdmin fraud review workflow.",
                "risk_score": 62,
                "metadata": {"demo": True, "reason": "seeded review example"},
            },
        )

        create_audit_log(
            actor=admin,
            action_type=AuditLog.ActionType.DEMO_DATA_SEEDED,
            severity=AuditLog.Severity.LOW,
            target_model="DemoData",
            target_display="HopeLedger demo dataset",
            message="Demo data was created or updated.",
            metadata={
                "users": 3,
                "charities": 1,
                "campaigns": 2,
                "help_requests": 1,
                "donations": 3,
                "source": "seed_demo_data",
            },
        )

        self.stdout.write(self.style.SUCCESS("Demo data created or updated successfully."))
        self.stdout.write("Demo login credentials:")
        for email, password in DEMO_PASSWORDS.items():
            self.stdout.write(f"  {email} / {password}")
        self.stdout.write(
            f"Created: 3 users, 1 charity, 2 campaigns, 1 help request, 3 donations."
        )

    @staticmethod
    def upsert_user(*, email, username, role, password=None, **defaults):
        user, _ = User.objects.update_or_create(
            email=email,
            defaults={"username": username, "role": role, **defaults},
        )
        user.set_password(password or DEMO_PASSWORDS[email])
        user.save()
        return user

    @staticmethod
    def upsert_successful_donation(*, donor, donation_type, amount, **targets):
        donation, _ = Donation.objects.update_or_create(
            donor=donor,
            donation_type=donation_type,
            message=targets.pop("message"),
            defaults={
                "amount": amount,
                "status": Donation.DonationStatus.SUCCESS,
                "donated_at": timezone.now(),
                "is_anonymous": False,
                "is_public": True,
                **targets,
            },
        )
        transaction_obj, _ = DonationTransaction.objects.update_or_create(
            donation=donation,
            defaults={
                "gateway_provider": DonationTransaction.GatewayProvider.MOCK,
                "gateway_payment_id": f"DEMO-{donation.transaction_id}",
                "raw_response": {"demo": True},
                "is_verified": True,
                "verified_at": timezone.now(),
            },
        )
        PublicLedgerEntry.objects.update_or_create(
            donation=donation,
            defaults={
                "transaction_id": donation.transaction_id,
                "donor_display_name": donor.get_full_name() or donor.username,
                "receiver_display_name": donation.receiver_name,
                "donation_type": donation.donation_type,
                "amount": donation.amount,
                "donated_at": donation.donated_at,
                "is_public": True,
            },
        )
        return donation

    @staticmethod
    def create_notification(recipient, title, message, notification_type, target, target_url):
        notification = Notification.objects.filter(
            recipient=recipient,
            title=title,
        ).first()
        defaults = {
            "message": message,
            "notification_type": notification_type,
            "target_model": target.__class__.__name__.lower() if target else "",
            "target_id": str(target.pk) if target else "",
            "target_url": target_url,
            "is_read": False,
            "metadata": {"demo": True},
        }
        if notification:
            for field, value in defaults.items():
                setattr(notification, field, value)
            notification.save()
        else:
            Notification.objects.create(recipient=recipient, title=title, **defaults)
