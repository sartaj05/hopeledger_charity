from django.conf import settings
from django.utils import timezone


class PaymentModeError(ValueError):
    """Raised when the configured payment mode cannot safely process a payment."""


def current_payment_mode():
    return getattr(
        settings,
        "PAYMENT_OPERATING_MODE",
        getattr(settings, "PAYMENT_MODE_DEMO_ONLY", "DEMO_ONLY"),
    )


def payment_capabilities():
    """Return the client-facing payment contract for the active settlement mode."""
    mode = current_payment_mode()
    demo_mode = getattr(settings, "PAYMENT_MODE_DEMO_ONLY", "DEMO_ONLY")
    merchant_mode = getattr(
        settings,
        "PAYMENT_MODE_CHARITY_MERCHANT",
        "CHARITY_MERCHANT",
    )
    aggregator_mode = getattr(
        settings,
        "PAYMENT_MODE_HOPELEDGER_AGGREGATOR",
        "HOPELEDGER_AGGREGATOR",
    )

    if mode == demo_mode:
        return {
            "mode": mode,
            "live_enabled": False,
            "mock_enabled": bool(getattr(settings, "DEBUG", False)),
            "supported_one_time_types": [],
            "recurring_enabled": False,
            "message": "Real donations are disabled in demo-only mode.",
        }

    if mode == merchant_mode:
        mock_enabled = bool(
            getattr(settings, "DEBUG", False)
            and not getattr(settings, "PAYMENT_MERCHANT_SETTLEMENT_ENABLED", False)
        )
        return {
            "mode": mode,
            "live_enabled": bool(
                getattr(settings, "PAYMENT_MERCHANT_SETTLEMENT_ENABLED", False)
            ),
            "mock_enabled": mock_enabled,
            "supported_one_time_types": (
                ["CHARITY", "CAMPAIGN", "HELP_REQUEST"]
                if mock_enabled
                else ["CHARITY", "CAMPAIGN"]
            ),
            "recurring_enabled": False,
            "message": (
                "One-time donations are available only for approved charities "
                "and their campaigns."
            ),
        }

    if mode == aggregator_mode:
        return {
            "mode": mode,
            "live_enabled": True,
            "mock_enabled": False,
            "supported_one_time_types": ["CHARITY", "CAMPAIGN"],
            "recurring_enabled": False,
            "message": (
                "Only charity and campaign donations are available until a "
                "separate recurring settlement route is approved."
            ),
        }

    return {
        "mode": mode,
        "live_enabled": False,
        "mock_enabled": False,
        "supported_one_time_types": [],
        "recurring_enabled": False,
        "message": "The payment operating mode is not supported.",
    }


def recipient_charity(payment):
    """Return the charity that must receive a charity or campaign payment."""
    donation_type = getattr(payment, "donation_type", None)

    if donation_type == "CHARITY":
        return getattr(payment, "charity", None)

    if donation_type == "CAMPAIGN":
        campaign = getattr(payment, "campaign", None)
        return getattr(campaign, "charity", None) if campaign else None

    return None


def validate_live_payment(payment, *, recurring=False):
    """Validate the active settlement contract before contacting Razorpay."""
    mode = current_payment_mode()

    if mode == getattr(settings, "PAYMENT_MODE_DEMO_ONLY", "DEMO_ONLY"):
        raise PaymentModeError(
            "Real donations are disabled in demo-only mode."
        )

    if recurring:
        raise PaymentModeError(
            "Recurring payments are disabled until a charity settlement route is approved."
        )

    if getattr(payment, "donation_type", None) == "HELP_REQUEST":
        raise PaymentModeError(
            "Help-request donations are disabled because HopeLedger does not receive funds for individuals."
        )

    if getattr(payment, "donor_source_classification", None) == "FOREIGN":
        verification = getattr(payment, "fcra_verification", None)
        if not verification or verification.status != "APPROVED":
            raise PaymentModeError(
                "Foreign-source donation is blocked until FCRA donor verification is approved."
            )

    if mode == getattr(settings, "PAYMENT_MODE_CHARITY_MERCHANT", "CHARITY_MERCHANT"):
        # Local development keeps the existing Razorpay test path available. A
        # production deployment must explicitly enable settlement and onboarding.
        if not getattr(settings, "PAYMENT_MERCHANT_SETTLEMENT_ENABLED", False):
            if getattr(settings, "DEBUG", False):
                return None
            raise PaymentModeError(
                "Charity-merchant settlement is not enabled for live payments."
            )

        charity = recipient_charity(payment)
        if not charity or not charity.can_receive_donations:
            raise PaymentModeError(
                "This payment target is not an approved charity receiving merchant."
            )

        if getattr(settings, "PAYMENT_MERCHANT_ONBOARDING_REQUIRED", True):
            onboarding_status = getattr(charity, "payment_onboarding_status", "")
            merchant_account_id = getattr(charity, "payment_merchant_account_id", "")
            active_status = getattr(
                charity.PaymentOnboardingStatus,
                "ACTIVE",
                "ACTIVE",
            )
            if onboarding_status != active_status or not merchant_account_id:
                raise PaymentModeError(
                    "This charity is not onboarded for merchant settlement yet."
                )

        if getattr(settings, "PAYMENT_BANK_VERIFICATION_REQUIRED", True):
            verified_status = getattr(
                charity.BankAccountVerificationStatus,
                "VERIFIED",
                "VERIFIED",
            )
            if getattr(charity, "bank_account_verification_status", "") != verified_status:
                raise PaymentModeError(
                    "This charity payout bank account has not been verified."
                )

        cooldown_until = getattr(charity, "payout_change_cooldown_until", None)
        if cooldown_until and cooldown_until > timezone.now():
            raise PaymentModeError(
                "Charity payout settlement is paused during the payout-account change cooldown."
            )

        return charity

    if mode == getattr(
        settings,
        "PAYMENT_MODE_HOPELEDGER_AGGREGATOR",
        "HOPELEDGER_AGGREGATOR",
    ):
        required_settings = (
            "PAYMENT_AGGREGATOR_COMPLIANCE_APPROVED",
            "PAYMENT_AGGREGATOR_SETTLEMENT_ENABLED",
            "PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE",
            "PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE",
        )
        if not all(getattr(settings, name, False) for name in required_settings):
            raise PaymentModeError(
                "HopeLedger aggregator settlement is not fully configured."
            )
        return None

    raise PaymentModeError("The configured payment operating mode is not supported.")


def merchant_order_extras(donation):
    charity = validate_live_payment(donation)
    merchant_account_id = getattr(charity, "payment_merchant_account_id", "")
    if not merchant_account_id:
        return {}

    return {
        "transfers": [
            {
                "account": merchant_account_id,
                "amount": int(donation.amount * 100),
                "currency": settings.RAZORPAY_CURRENCY,
            }
        ]
    }


def aggregator_order_extras(donation):
    validate_live_payment(donation)
    return {
        "notes": {
            "settlement_model": "HOPELEDGER_AGGREGATOR",
            "escrow_account_reference": settings.PAYMENT_AGGREGATOR_ESCROW_ACCOUNT_REFERENCE,
            "authorization_reference": settings.PAYMENT_AGGREGATOR_AUTHORIZATION_REFERENCE,
        }
    }


def payment_order_extras(donation):
    if current_payment_mode() == getattr(
        settings,
        "PAYMENT_MODE_HOPELEDGER_AGGREGATOR",
        "HOPELEDGER_AGGREGATOR",
    ):
        return aggregator_order_extras(donation)
    return merchant_order_extras(donation)
